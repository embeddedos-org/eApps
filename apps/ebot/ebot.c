// SPDX-License-Identifier: MIT
// eBot — EoS LVGL Application
#include "ebot.h"
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#ifdef EAPPS_PLATFORM_EOS
#include "eos_sdk.h"
#endif

/* ── Network includes (platform-specific) ── */
#ifdef _WIN32
  #include <winsock2.h>
  #include <ws2tcpip.h>
  #pragma comment(lib, "ws2_32.lib")
  #define CLOSE_SOCKET closesocket
#else
  #include <errno.h>
  #include <sys/socket.h>
  #include <sys/time.h>
  #include <netinet/in.h>
  #include <arpa/inet.h>
  #include <unistd.h>
  #define CLOSE_SOCKET close
#endif

/* ══════════════════════════════════════════════════════════════════════
 *  HTTP transport — talks to EAI Ebot Server (/v1/chat, /v1/complete…)
 * ══════════════════════════════════════════════════════════════════════ */

/* A server may close the connection before it has read the whole request.
 * send() must then fail instead of ending the program with SIGPIPE: Linux has
 * a flag for that, macOS a socket option (set in ebot_socket_setup). Windows
 * has no SIGPIPE. */
#if defined(_WIN32) || defined(SO_NOSIGPIPE)
  #define EBOT_SEND_FLAGS 0
#elif defined(MSG_NOSIGNAL)
  #define EBOT_SEND_FLAGS MSG_NOSIGNAL
#else
  #error "eBot: this platform needs a way to send() without raising SIGPIPE"
#endif

static int ebot_set_timeout(int fd, int option, uint32_t timeout_ms) {
#ifdef _WIN32
    DWORD tv = timeout_ms;
#else
    struct timeval tv;
    tv.tv_sec  = (time_t)(timeout_ms / 1000);
    tv.tv_usec = (suseconds_t)(timeout_ms % 1000 * 1000);
#endif
    return setsockopt(fd, SOL_SOCKET, option, (const char *)&tv, sizeof(tv));
}

/* Set before connect(): a send() or recv() that makes no progress for
 * `timeout_ms` fails (0: no limit), and send() never raises SIGPIPE. Linux
 * applies the send limit to connect() as well; macOS, iOS and Windows do not,
 * so there connect() waits as long as the system lets it.
 * 0, or -1 when an option cannot be set. */
static int ebot_socket_setup(int fd, uint32_t timeout_ms) {
    if (ebot_set_timeout(fd, SO_SNDTIMEO, timeout_ms) != 0 ||
        ebot_set_timeout(fd, SO_RCVTIMEO, timeout_ms) != 0)
        return -1;
#ifdef SO_NOSIGPIPE
    int on = 1;
    if (setsockopt(fd, SOL_SOCKET, SO_NOSIGPIPE, &on, sizeof(on)) != 0) return -1;
#endif
    return 0;
}

#ifndef _WIN32
static uint64_t ebot_now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000 + (uint64_t)ts.tv_nsec / 1000000;
}

/* After a signal ended a wait that began at `since`: leave the next wait only
 * the rest of the time limit. False when no time is left. */
static bool ebot_wait_again(int fd, int option, uint32_t timeout_ms, uint64_t since) {
    if (timeout_ms == 0) return true;
    uint64_t waited = ebot_now_ms() - since;
    return waited < timeout_ms &&
           ebot_set_timeout(fd, option, timeout_ms - (uint32_t)waited) == 0;
}
#endif

/* One send() or recv(), repeated when a signal interrupts it. All waits
 * together take no longer than `timeout_ms`. */
static int ebot_transfer(int fd, bool sending, char *data, int len, uint32_t timeout_ms) {
#ifdef _WIN32
    (void)timeout_ms;
    return sending ? send(fd, data, len, EBOT_SEND_FLAGS) : recv(fd, data, len, 0);
#else
    int option = sending ? SO_SNDTIMEO : SO_RCVTIMEO;
    uint64_t since = ebot_now_ms();
    bool interrupted = false;
    for (;;) {
        ssize_t n = sending ? send(fd, data, (size_t)len, EBOT_SEND_FLAGS)
                            : recv(fd, data, (size_t)len, 0);
        if (n < 0 && errno == EINTR && ebot_wait_again(fd, option, timeout_ms, since)) {
            interrupted = true;
            continue;
        }
        if (n > 0 && interrupted && ebot_set_timeout(fd, option, timeout_ms) != 0) return -1;
        return (int)n;
    }
#endif
}

/* Send all of `data`; one send() may take only part of it. 0, or -1. */
static int ebot_send_all(int fd, const char *data, size_t len, uint32_t timeout_ms) {
    while (len > 0) {
        int chunk = len > 65536 ? 65536 : (int)len;  /* Windows takes an int */
        int n = ebot_transfer(fd, true, (char *)data, chunk, timeout_ms);
        if (n <= 0) return -1;
        data += n;
        len  -= (size_t)n;
    }
    return 0;
}

/* Whether `text` starts with `prefix` (lower case) in any case. */
static bool ebot_starts_with(const char *text, const char *prefix) {
    while (*prefix && tolower((unsigned char)*text) == *prefix) text++, prefix++;
    return !*prefix;
}

/* What follows `name` ("content-length:") in the response headers, which end
 * at `end`; NULL when there is no such header. */
static const char *ebot_header(const char *response, const char *end, const char *name) {
    const char *line = strstr(response, "\r\n");
    for (; line && line < end; line = strstr(line + 2, "\r\n")) {
        if (!ebot_starts_with(line + 2, name)) continue;
        const char *value = line + 2 + strlen(name);
        while (*value == ' ' || *value == '\t') value++;
        return value;
    }
    return NULL;
}

/* The Content-Length in the response headers; -1 when there is none. */
static long ebot_content_length(const char *response, const char *end) {
    const char *value = ebot_header(response, end, "content-length:");
    if (!value) return -1;
    char *stop;
    long length = strtol(value, &stop, 10);
    return stop != value && length >= 0 ? length : -1;
}

/* Walk a body sent with "Transfer-Encoding: chunked": <size in hex> CRLF
 * <data> CRLF, up to a chunk of size 0. True when that last chunk is there.
 * `out` (may be NULL, or `body` itself) gets the data that has arrived. */
static bool ebot_chunks(const char *body, size_t len, char *out) {
    size_t at = 0, done = 0;
    bool last = false;
    while (at < len && isxdigit((unsigned char)body[at])) {
        const char *eol = strstr(body + at, "\r\n");
        if (!eol) break;
        unsigned long size = strtoul(body + at, NULL, 16);
        if (size == 0) {
            last = true;
            break;
        }
        size_t start = (size_t)(eol + 2 - body), here = len - start;
        if (size < here) here = size;
        if (out) memmove(out + done, body + start, here);
        done += here;
        if (here < size) break;
        at = start + here + 2;
    }
    if (out) out[done] = '\0';
    return last;
}

/* 0 with the body in `response`, 1 when only the start of it fits there, or
 * -1 when there is no complete answer. */
static int ebot_http_request(ebot_state_t *s, const char *method,
                             const char *path, const char *body,
                             char *response, int max_len) {
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0) return -1;

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port   = htons(s->port);
    inet_pton(AF_INET, s->host, &addr.sin_addr);

    if (ebot_socket_setup(fd, s->timeout_ms) < 0 ||
        connect(fd, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
        CLOSE_SOCKET(fd);
        s->connected = false;
        return -1;
    }
    s->connected = true;

    /* Only the headers go through this buffer; the body is sent from the
     * caller's memory. Formatting both into one buffer let a body near
     * sizeof(request) push the request past it, and send() then read beyond
     * the buffer by snprintf's would-be length. */
    char request[EBOT_RESPONSE_BUF];
    size_t blen = body ? strlen(body) : 0;
    int rlen;
    if (blen > 0) {
        rlen = snprintf(request, sizeof(request),
            "%s %s HTTP/1.1\r\n"
            "Host: %s:%d\r\n"
            "Content-Type: application/json\r\n"
            "Content-Length: %zu\r\n"
            "Connection: close\r\n\r\n",
            method, path, s->host, s->port, blen);
    } else {
        rlen = snprintf(request, sizeof(request),
            "%s %s HTTP/1.1\r\n"
            "Host: %s:%d\r\n"
            "Connection: close\r\n\r\n",
            method, path, s->host, s->port);
    }
    if (rlen < 0 || (size_t)rlen >= sizeof(request) ||
        ebot_send_all(fd, request, (size_t)rlen, s->timeout_ms) < 0 ||
        ebot_send_all(fd, body, blen, s->timeout_ms) < 0) {
        CLOSE_SOCKET(fd);
        s->connected = false;
        return -1;
    }

    /* The response ends with the last chunk, or after Content-Length bytes, or
     * without either header when the server closes the connection. One that
     * stops earlier (time limit, reset, early close) is an error, not a short
     * answer. */
    int total = 0, n = 0;
    size_t head = 0;  /* length of the headers, once they are all here */
    bool chunked = false, last_chunk = false;
    long expected = -1;
    response[0] = '\0';
    while (total < max_len - 1 && !last_chunk && (expected < 0 || total < expected)) {
        n = ebot_transfer(fd, false, response + total, max_len - 1 - total, s->timeout_ms);
        if (n <= 0) break;
        total += n;
        response[total] = '\0';
        const char *end = head ? NULL : strstr(response, "\r\n\r\n");
        if (end) {
            head = (size_t)(end + 4 - response);
            const char *coding = ebot_header(response, end, "transfer-encoding:");
            chunked = coding && ebot_starts_with(coding, "chunked");
            long length = chunked ? -1 : ebot_content_length(response, end);
            if (length > max_len) length = max_len;  /* more than fits here */
            if (length >= 0) expected = (long)head + length;
        }
        if (chunked) last_chunk = ebot_chunks(response + head, (size_t)total - head, NULL);
    }
    bool full = total == max_len - 1;
    bool cut = full && expected >= 0 && total < expected;
    if (full && expected < 0 && !last_chunk) {  /* is there more, or is it the end? */
        char more;
        n = ebot_transfer(fd, false, &more, 1, s->timeout_ms);
        cut = n > 0;
    }
    CLOSE_SOCKET(fd);
    bool complete = head && (chunked ? last_chunk : expected >= 0 ? total >= expected : n == 0);
    if (!cut && !complete) {
        s->connected = false;
        return -1;
    }

    if (chunked) ebot_chunks(response + head, (size_t)total - head, response + head);
    if (head) memmove(response, response + head, strlen(response + head) + 1);
    return cut ? 1 : 0;
}

/* ── Simple JSON value extractor (no dependency on cJSON) ── */
static const char *json_get_string(const char *json, const char *key,
                                   char *out, int max_len) {
    char pattern[128];
    snprintf(pattern, sizeof(pattern), "\"%s\"", key);
    const char *p = strstr(json, pattern);
    if (!p) return NULL;
    p = strchr(p + strlen(pattern), ':');
    if (!p) return NULL;
    while (*p == ':' || *p == ' ' || *p == '\t') p++;
    if (*p == '"') {
        p++;
        int i = 0;
        while (*p && *p != '"' && i < max_len - 1) {
            if (*p == '\\' && *(p + 1)) { p++; }
            out[i++] = *p++;
        }
        out[i] = '\0';
        return out;
    }
    return NULL;
}

/* Whether the string value of `key` has its closing quote and is no longer
 * than `max_len` - 1. */
static bool json_string_fits(const char *json, const char *key, size_t max_len) {
    char pattern[128];
    snprintf(pattern, sizeof(pattern), "\"%s\"", key);
    const char *p = strstr(json, pattern);
    if (p) p = strchr(p + strlen(pattern), ':');
    if (p) p = strchr(p, '"');
    if (!p) return false;
    size_t len = 0;
    for (p++; *p && *p != '"'; p++, len++)
        if (*p == '\\' && *(p + 1)) p++;
    return *p == '"' && len < max_len;
}

/* ── Add a message to chat history ── */
static void ebot_add_message(ebot_state_t *s, ebot_msg_type_t type,
                              const char *text) {
    if (s->msg_count >= EBOT_MAX_MESSAGES) {
        memmove(&s->messages[0], &s->messages[1],
                sizeof(ebot_message_t) * (EBOT_MAX_MESSAGES - 1));
        s->msg_count = EBOT_MAX_MESSAGES - 1;
    }
    ebot_message_t *msg = &s->messages[s->msg_count++];
    msg->type = type;
    strncpy(msg->text, text, EBOT_MAX_MSG_LEN - 1);
    msg->text[EBOT_MAX_MSG_LEN - 1] = '\0';
    msg->timestamp = (uint32_t)time(NULL);
}

/* Add the server's reply. When a part of it is missing, its end says so. */
static void ebot_add_reply(ebot_state_t *s, const char *reply, bool cut) {
    static const char note[] = " [cut off: the answer is too long]";
    if (!cut) {
        ebot_add_message(s, EBOT_MSG_BOT, reply);
        return;
    }
    char text[EBOT_MAX_MSG_LEN];
    size_t len = strlen(reply), room = sizeof(text) - sizeof(note);
    if (len > room) {
        len = room;
        while (len > 0 && ((unsigned char)reply[len] & 0xC0) == 0x80) len--;  /* whole UTF-8 characters */
    }
    memcpy(text, reply, len);
    memcpy(text + len, note, sizeof(note));
    ebot_add_message(s, EBOT_MSG_BOT, text);
}

/* The reply is the string under `key` or `other` (may be NULL), or else the
 * whole response. `cut`: the response itself was too long. */
static void ebot_add_reply_from(ebot_state_t *s, const char *response, const char *key,
                                const char *other, bool cut) {
    char reply[EBOT_MAX_MSG_LEN];
    if (!json_get_string(response, key, reply, sizeof(reply))) {
        key = other;
        if (!key || !json_get_string(response, key, reply, sizeof(reply))) {
            ebot_add_reply(s, response, cut || strlen(response) >= EBOT_MAX_MSG_LEN);
            return;
        }
    }
    ebot_add_reply(s, reply, cut || !json_string_fits(response, key, sizeof(reply)));
}

/* ══════════════════════════════════════════════════════════════════════
 *  Public API — state management and EAI communication
 * ══════════════════════════════════════════════════════════════════════ */

int ebot_state_init(ebot_state_t *state, const char *host, uint16_t port) {
    if (!state) return -1;
    memset(state, 0, sizeof(*state));
    strncpy(state->host, host ? host : EBOT_DEFAULT_HOST, 255);
    state->port       = port ? port : EBOT_DEFAULT_PORT;
    state->timeout_ms = 30000;
    state->connected  = false;
#ifdef _WIN32
    WSADATA wsa;
    WSAStartup(MAKEWORD(2, 2), &wsa);
#endif
    ebot_add_message(state, EBOT_MSG_SYSTEM,
        "eBot v" EBOT_VERSION " — connected to EAI. Type a message to begin.");
    return 0;
}

/* {"key":"text"} in a buffer sized for the text, so a long text is never cut
 * off. The caller frees it; NULL when out of memory. */
static char *ebot_json_body(const char *key, const char *text) {
    size_t size = sizeof("{\"\":\"\"}") + strlen(key) + strlen(text);
    char *body = (char *)malloc(size);
    if (body) snprintf(body, size, "{\"%s\":\"%s\"}", key, text);
    return body;
}

int ebot_send_message(ebot_state_t *state, const char *message) {
    if (!state || !message || !*message) return -1;

    ebot_add_message(state, EBOT_MSG_USER, message);

    char *body = ebot_json_body("message", message);
    if (!body) return -1;

    char *response = (char *)malloc(EBOT_RESPONSE_BUF);
    if (!response) {
        free(body);
        return -1;
    }

    int rc = ebot_http_request(state, "POST", "/v1/chat", body,
                               response, EBOT_RESPONSE_BUF);
    free(body);
    if (rc >= 0) {
        ebot_add_reply_from(state, response, "response", "text", rc == 1);

        char tool_name[128];
        if (json_get_string(response, "tool_call", tool_name, sizeof(tool_name))) {
            char tool_msg[EBOT_MAX_MSG_LEN];
            snprintf(tool_msg, sizeof(tool_msg), "[Tool Call] %s", tool_name);
            ebot_add_message(state, EBOT_MSG_TOOL_CALL, tool_msg);
        }
        state->total_requests++;
    } else {
        ebot_add_message(state, EBOT_MSG_ERROR,
            "Failed to connect to EAI server.");
    }

    free(response);
    return rc < 0 ? -1 : 0;
}

int ebot_complete(ebot_state_t *state, const char *prompt) {
    if (!state || !prompt) return -1;

    ebot_add_message(state, EBOT_MSG_USER, prompt);

    char *body = ebot_json_body("prompt", prompt);
    if (!body) return -1;

    char *response = (char *)malloc(EBOT_RESPONSE_BUF);
    if (!response) {
        free(body);
        return -1;
    }

    int rc = ebot_http_request(state, "POST", "/v1/complete", body,
                               response, EBOT_RESPONSE_BUF);
    free(body);
    if (rc >= 0) {
        ebot_add_reply_from(state, response, "text", NULL, rc == 1);
        state->total_requests++;
    } else {
        ebot_add_message(state, EBOT_MSG_ERROR,
            "Completion request failed.");
    }

    free(response);
    return rc < 0 ? -1 : 0;
}

/* The three functions below fail when the answer does not fit (rc 1): a part of
 * a list must not pass for the whole list. What `state` had before is kept. */
int ebot_fetch_status(ebot_state_t *state) {
    if (!state) return -1;
    char *response = (char *)malloc(EBOT_RESPONSE_BUF);
    if (!response) return -1;

    int rc = ebot_http_request(state, "GET", "/v1/status", NULL,
                               response, EBOT_RESPONSE_BUF);
    if (rc == 0) {
        char val[64];
        if (json_get_string(response, "total_requests", val, sizeof(val)))
            state->total_requests = (uint32_t)atoi(val);
        if (json_get_string(response, "total_tokens", val, sizeof(val)))
            state->total_tokens = (uint32_t)atoi(val);
    }

    free(response);
    return rc == 0 ? 0 : -1;
}

int ebot_fetch_models(ebot_state_t *state) {
    if (!state) return -1;
    char *response = (char *)malloc(EBOT_RESPONSE_BUF);
    if (!response) return -1;

    int rc = ebot_http_request(state, "GET", "/v1/models", NULL,
                               response, EBOT_RESPONSE_BUF);
    if (rc == 0) {
        state->model_count = 0;
        const char *p = strstr(response, "\"name\""); /* p + 1 then finds the next */
        while (p && state->model_count < EBOT_MAX_MODELS) {
            char name[64];
            if (!json_get_string(p, "name", name, sizeof(name))) break;
            strncpy(state->models[state->model_count].name, name, 63);
            state->models[state->model_count].name[63] = '\0';

            char tier[16];
            if (json_get_string(p, "tier", tier, sizeof(tier))) {
                strncpy(state->models[state->model_count].tier, tier, 15);
                state->models[state->model_count].tier[15] = '\0';
            }

            char params[16];
            if (json_get_string(p, "params", params, sizeof(params))) {
                strncpy(state->models[state->model_count].params, params, 15);
                state->models[state->model_count].params[15] = '\0';
            }

            state->model_count++;
            p = strstr(p + 1, "\"name\"");
            if (!p) break;
        }
    }

    free(response);
    return rc == 0 ? 0 : -1;
}

int ebot_fetch_tools(ebot_state_t *state) {
    if (!state) return -1;
    char *response = (char *)malloc(EBOT_RESPONSE_BUF);
    if (!response) return -1;

    int rc = ebot_http_request(state, "GET", "/v1/tools", NULL,
                               response, EBOT_RESPONSE_BUF);
    if (rc == 0) {
        state->tool_count = 0;
        const char *p = strstr(response, "\"name\""); /* p + 1 then finds the next */
        while (p && state->tool_count < EBOT_MAX_TOOLS) {
            char name[64];
            if (!json_get_string(p, "name", name, sizeof(name))) break;
            strncpy(state->tools[state->tool_count].name, name, 63);
            state->tools[state->tool_count].name[63] = '\0';

            char desc[256];
            if (json_get_string(p, "description", desc, sizeof(desc))) {
                strncpy(state->tools[state->tool_count].description, desc, 255);
                state->tools[state->tool_count].description[255] = '\0';
            }

            char perm[64];
            if (json_get_string(p, "permission", perm, sizeof(perm))) {
                strncpy(state->tools[state->tool_count].permission, perm, 63);
                state->tools[state->tool_count].permission[63] = '\0';
            }

            state->tool_count++;
            p = strstr(p + 1, "\"name\"");
            if (!p) break;
        }
    }

    free(response);
    return rc == 0 ? 0 : -1;
}

int ebot_reset_session(ebot_state_t *state) {
    if (!state) return -1;
    char response[1024];
    int rc = ebot_http_request(state, "POST", "/v1/reset", "{}",
                               response, sizeof(response));
    if (rc >= 0) {
        state->msg_count = 0;
        ebot_add_message(state, EBOT_MSG_SYSTEM, "Session reset.");
    }
    return rc < 0 ? -1 : 0;
}

/* ══════════════════════════════════════════════════════════════════════
 *  CLI mode — `ebot chat "msg"`, `ebot complete "prompt"`, etc.
 * ══════════════════════════════════════════════════════════════════════ */

static void ebot_cli_usage(void) {
    printf(
        "eBot v" EBOT_VERSION " — AI chat client for EAI\n\n"
        "Usage:\n"
        "  ebot chat \"message\"              Send a chat message\n"
        "  ebot complete \"prompt\"            Single-shot completion\n"
        "  ebot models                       List available LLM models\n"
        "  ebot tools                        List available tools\n"
        "  ebot status                       Show server status\n"
        "  ebot reset                        Reset conversation\n"
        "  ebot interactive                  Interactive chat mode\n"
        "\n"
        "Options:\n"
        "  --host <ip>                       EAI server host (default: %s)\n"
        "  --port <port>                     EAI server port (default: %d)\n"
        "  --help                            Show this help\n",
        EBOT_DEFAULT_HOST, EBOT_DEFAULT_PORT);
}

static void ebot_cli_interactive(ebot_state_t *state) {
    printf("eBot v" EBOT_VERSION " interactive mode\n");
    printf("Server: %s:%d\n", state->host, state->port);
    printf("Type 'quit' to exit, 'reset' to clear history\n\n");

    char input[EBOT_MAX_MSG_LEN];
    while (1) {
        printf("\033[36myou>\033[0m ");
        fflush(stdout);
        if (!fgets(input, sizeof(input), stdin)) break;

        size_t len = strlen(input);
        if (len > 0 && input[len - 1] == '\n') input[len - 1] = '\0';
        if (strlen(input) == 0) continue;

        if (strcmp(input, "quit") == 0 || strcmp(input, "exit") == 0) break;
        if (strcmp(input, "reset") == 0) {
            ebot_reset_session(state);
            printf("\033[33m[session reset]\033[0m\n");
            continue;
        }
        if (strcmp(input, "models") == 0) {
            if (ebot_fetch_models(state) != 0) {
                printf("\033[31merror>\033[0m Could not fetch the models\n");
                continue;
            }
            for (int i = 0; i < state->model_count; i++) {
                printf("  %s%s (%s, %s)\n",
                       state->models[i].active ? "* " : "  ",
                       state->models[i].name,
                       state->models[i].tier,
                       state->models[i].params);
            }
            continue;
        }
        if (strcmp(input, "tools") == 0) {
            if (ebot_fetch_tools(state) != 0) {
                printf("\033[31merror>\033[0m Could not fetch the tools\n");
                continue;
            }
            for (int i = 0; i < state->tool_count; i++) {
                printf("  %s — %s [%s]\n",
                       state->tools[i].name,
                       state->tools[i].description,
                       state->tools[i].permission);
            }
            continue;
        }
        if (strcmp(input, "status") == 0) {
            if (ebot_fetch_status(state) != 0) {
                printf("\033[31merror>\033[0m Could not fetch the status\n");
                continue;
            }
            printf("  Requests: %u  Tokens: %u  Connected: %s\n",
                   state->total_requests, state->total_tokens,
                   state->connected ? "yes" : "no");
            continue;
        }

        if (ebot_send_message(state, input) == 0) {
            ebot_message_t *last = &state->messages[state->msg_count - 1];
            if (last->type == EBOT_MSG_TOOL_CALL) {
                printf("\033[35m%s\033[0m\n", last->text);
                if (state->msg_count >= 2) {
                    ebot_message_t *reply = &state->messages[state->msg_count - 2];
                    if (reply->type == EBOT_MSG_BOT)
                        printf("\033[32mbot>\033[0m %s\n", reply->text);
                }
            } else if (last->type == EBOT_MSG_BOT) {
                printf("\033[32mbot>\033[0m %s\n", last->text);
            } else if (last->type == EBOT_MSG_ERROR) {
                printf("\033[31merror>\033[0m %s\n", last->text);
            }
        } else {
            printf("\033[31merror>\033[0m Connection failed\n");
        }
    }
}

int ebot_cli_main(int argc, char **argv) {
    const char *host = EBOT_DEFAULT_HOST;
    uint16_t port = EBOT_DEFAULT_PORT;

    int cmd_idx = 1;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--host") == 0 && i + 1 < argc) {
            host = argv[++i];
            cmd_idx = i + 1;
        } else if (strcmp(argv[i], "--port") == 0 && i + 1 < argc) {
            port = (uint16_t)atoi(argv[++i]);
            cmd_idx = i + 1;
        } else if (strcmp(argv[i], "--help") == 0) {
            ebot_cli_usage();
            return 0;
        } else {
            cmd_idx = i;
            break;
        }
    }

    if (cmd_idx >= argc) {
        ebot_cli_usage();
        return 1;
    }

    ebot_state_t state;
    ebot_state_init(&state, host, port);

    const char *cmd = argv[cmd_idx];

    if (strcmp(cmd, "chat") == 0) {
        if (cmd_idx + 1 >= argc) {
            fprintf(stderr, "Usage: ebot chat \"message\"\n");
            return 1;
        }
        if (ebot_send_message(&state, argv[cmd_idx + 1]) == 0) {
            ebot_message_t *last = &state.messages[state.msg_count - 1];
            printf("%s\n", last->text);
        } else {
            fprintf(stderr, "Error: could not reach EAI at %s:%d\n", host, port);
            return 1;
        }
    } else if (strcmp(cmd, "complete") == 0) {
        if (cmd_idx + 1 >= argc) {
            fprintf(stderr, "Usage: ebot complete \"prompt\"\n");
            return 1;
        }
        if (ebot_complete(&state, argv[cmd_idx + 1]) == 0) {
            ebot_message_t *last = &state.messages[state.msg_count - 1];
            printf("%s\n", last->text);
        } else {
            fprintf(stderr, "Error: completion failed\n");
            return 1;
        }
    } else if (strcmp(cmd, "models") == 0) {
        if (ebot_fetch_models(&state) == 0) {
            printf("Available models:\n");
            for (int i = 0; i < state.model_count; i++) {
                printf("  %s%s (%s, %s)\n",
                       state.models[i].active ? "* " : "  ",
                       state.models[i].name,
                       state.models[i].tier,
                       state.models[i].params);
            }
        } else {
            fprintf(stderr, "Error: could not fetch models\n");
            return 1;
        }
    } else if (strcmp(cmd, "tools") == 0) {
        if (ebot_fetch_tools(&state) == 0) {
            printf("Available tools:\n");
            for (int i = 0; i < state.tool_count; i++) {
                printf("  %-20s %s [%s]\n",
                       state.tools[i].name,
                       state.tools[i].description,
                       state.tools[i].permission);
            }
        } else {
            fprintf(stderr, "Error: could not fetch tools\n");
            return 1;
        }
    } else if (strcmp(cmd, "status") == 0) {
        if (ebot_fetch_status(&state) == 0) {
            printf("EAI Server: %s:%d\n", state.host, state.port);
            printf("Requests: %u  Tokens: %u\n",
                   state.total_requests, state.total_tokens);
        } else {
            fprintf(stderr, "Error: could not fetch status\n");
            return 1;
        }
    } else if (strcmp(cmd, "reset") == 0) {
        if (ebot_reset_session(&state) == 0) {
            printf("Session reset.\n");
        } else {
            fprintf(stderr, "Error: could not reset session\n");
            return 1;
        }
    } else if (strcmp(cmd, "interactive") == 0) {
        ebot_cli_interactive(&state);
    } else {
        fprintf(stderr, "Unknown command: %s\n", cmd);
        ebot_cli_usage();
        return 1;
    }

    return 0;
}

/* ══════════════════════════════════════════════════════════════════════
 *  GUI — LVGL chat interface (touchscreen / desktop)
 * ══════════════════════════════════════════════════════════════════════ */

static ebot_state_t g_ebot;
static lv_obj_t    *g_chat_list;
static lv_obj_t    *g_input_ta;
static lv_obj_t    *g_status_label;
static lv_obj_t    *g_model_dropdown;

static void ebot_gui_refresh_chat(void) {
    if (!g_chat_list) return;
    lv_obj_clean(g_chat_list);

    for (int i = 0; i < g_ebot.msg_count; i++) {
        ebot_message_t *m = &g_ebot.messages[i];
        lv_obj_t *bubble = lv_obj_create(g_chat_list);
        lv_obj_set_width(bubble, lv_pct(85));
        lv_obj_set_height(bubble, LV_SIZE_CONTENT);
        lv_obj_set_style_pad_all(bubble, 8, 0);
        lv_obj_set_style_radius(bubble, 12, 0);

        switch (m->type) {
        case EBOT_MSG_USER:
            lv_obj_set_style_bg_color(bubble, lv_color_hex(0x1565C0), 0);
            lv_obj_align(bubble, LV_ALIGN_RIGHT_MID, 0, 0);
            break;
        case EBOT_MSG_BOT:
            lv_obj_set_style_bg_color(bubble, lv_color_hex(0x2E7D32), 0);
            lv_obj_align(bubble, LV_ALIGN_LEFT_MID, 0, 0);
            break;
        case EBOT_MSG_TOOL_CALL:
            lv_obj_set_style_bg_color(bubble, lv_color_hex(0x6A1B9A), 0);
            lv_obj_align(bubble, LV_ALIGN_LEFT_MID, 0, 0);
            break;
        case EBOT_MSG_SYSTEM:
            lv_obj_set_style_bg_color(bubble, lv_color_hex(0x424242), 0);
            lv_obj_align(bubble, LV_ALIGN_CENTER, 0, 0);
            break;
        case EBOT_MSG_ERROR:
            lv_obj_set_style_bg_color(bubble, lv_color_hex(0xC62828), 0);
            lv_obj_align(bubble, LV_ALIGN_LEFT_MID, 0, 0);
            break;
        }

        lv_obj_t *label = lv_label_create(bubble);
        lv_label_set_long_mode(label, LV_LABEL_LONG_WRAP);
        lv_obj_set_width(label, lv_pct(100));
        lv_label_set_text(label, m->text);
        lv_obj_set_style_text_color(label, lv_color_hex(0xFFFFFF), 0);
    }

    lv_obj_scroll_to_y(g_chat_list, LV_COORD_MAX, LV_ANIM_ON);
}

static void ebot_gui_update_status(void) {
    if (!g_status_label) return;
    char buf[128];
    snprintf(buf, sizeof(buf), "%s:%d | %s | Req: %u",
             g_ebot.host, g_ebot.port,
             g_ebot.connected ? "Connected" : "Disconnected",
             g_ebot.total_requests);
    lv_label_set_text(g_status_label, buf);
}

static void ebot_gui_send_cb(lv_event_t *e) {
    (void)e;
    if (!g_input_ta) return;
    const char *text = lv_textarea_get_text(g_input_ta);
    if (!text || !*text) return;

    ebot_send_message(&g_ebot, text);
    lv_textarea_set_text(g_input_ta, "");
    ebot_gui_refresh_chat();
    ebot_gui_update_status();
}

static void ebot_gui_input_cb(lv_event_t *e) {
    lv_event_code_t code = lv_event_get_code(e);
    if (code == LV_EVENT_READY) {
        ebot_gui_send_cb(e);
    }
}

static void ebot_gui_reset_cb(lv_event_t *e) {
    (void)e;
    ebot_reset_session(&g_ebot);
    ebot_gui_refresh_chat();
    ebot_gui_update_status();
}

static void ebot_gui_tools_cb(lv_event_t *e) {
    (void)e;
    if (ebot_fetch_tools(&g_ebot) != 0) {
        ebot_add_message(&g_ebot, EBOT_MSG_ERROR, "Could not fetch the tools.");
        ebot_gui_refresh_chat();
        return;
    }
    char buf[EBOT_MAX_MSG_LEN] = "Available tools:\n";
    for (int i = 0; i < g_ebot.tool_count; i++) {
        char line[320];
        snprintf(line, sizeof(line), "• %s — %s\n",
                 g_ebot.tools[i].name, g_ebot.tools[i].description);
        strncat(buf, line, sizeof(buf) - strlen(buf) - 1);
    }
    ebot_add_message(&g_ebot, EBOT_MSG_SYSTEM, buf);
    ebot_gui_refresh_chat();
}

static void ebot_gui_models_cb(lv_event_t *e) {
    (void)e;
    if (ebot_fetch_models(&g_ebot) != 0) {
        ebot_add_message(&g_ebot, EBOT_MSG_ERROR, "Could not fetch the models.");
        ebot_gui_refresh_chat();
        return;
    }
    if (g_model_dropdown) {
        char opts[1024] = "";
        for (int i = 0; i < g_ebot.model_count; i++) {
            if (i > 0) strncat(opts, "\n", sizeof(opts) - strlen(opts) - 1);
            strncat(opts, g_ebot.models[i].name,
                    sizeof(opts) - strlen(opts) - 1);
        }
        lv_dropdown_set_options(g_model_dropdown, opts);
    }
}

#include <stdbool.h>
typedef struct {
    lv_obj_t *lbl_title;
    lv_obj_t *lbl_status;
    lv_timer_t *timer;
} ebot_ctx_t;
static ebot_ctx_t ctx;
static bool ebot_init(lv_obj_t *parent) {
    ctx.lbl_title = lv_label_create(parent);
    lv_obj_set_style_text_font(ctx.lbl_title, &lv_font_montserrat_24, 0);
    lv_obj_align(ctx.lbl_title, LV_ALIGN_TOP_MID, 0, 16);
    lv_label_set_text(ctx.lbl_title, "eBot");
    ctx.lbl_status = lv_label_create(parent);
    lv_obj_align(ctx.lbl_status, LV_ALIGN_CENTER, 0, 0);
    lv_label_set_text(ctx.lbl_status, "AI assistant chatbot\nv2.0.0 — Ready");
    lv_obj_t *btn = lv_btn_create(parent);
    lv_obj_align(btn, LV_ALIGN_BOTTOM_MID, 0, -16);
    lv_obj_t *lbl = lv_label_create(btn);
    lv_label_set_text(lbl, "Open");
    ctx.timer = NULL;
    return true;
}
static void ebot_deinit(void) { }
static void ebot_on_show(void) { }
static void ebot_on_hide(void) { }
const eapps_app_info_t ebot_info = {
    .id = "ebot", .name = "eBot", .icon = "bot",
    .description = "AI assistant chatbot", .category = EAPPS_CAT_SYSTEM, .version = "2.0.0",
};
const eapps_app_lifecycle_t ebot_lifecycle = {
    .init = ebot_init, .deinit = ebot_deinit,
    .on_show = ebot_on_show, .on_hide = ebot_on_hide,
};
