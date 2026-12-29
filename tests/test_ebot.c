// SPDX-License-Identifier: MIT
// eBot client tests: list parsing against a canned loopback HTTP server.
// POSIX only (fork + BSD sockets); tests/CMakeLists.txt builds it on UNIX.
#include "eapps_test.h"
#include "ebot.h"

#include <arpa/inet.h>
#include <netinet/in.h>
#include <signal.h>
#include <stdlib.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <sys/wait.h>
#include <unistd.h>

/* Listen on 127.0.0.1 (any free port) and fork a child that answers one
 * request with `body`, then exits. Returns the child's pid, or -1. */
static pid_t serve_once(const char *body, uint16_t *port) {
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0)
        return -1;
    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    socklen_t len = sizeof(addr);
    if (bind(fd, (struct sockaddr *)&addr, sizeof(addr)) < 0 || listen(fd, 1) < 0 ||
        getsockname(fd, (struct sockaddr *)&addr, &len) < 0) {
        close(fd);
        return -1;
    }
    *port = ntohs(addr.sin_port);

    pid_t pid = fork();
    if (pid != 0) {
        close(fd);
        return pid;
    }

    int c = accept(fd, NULL, NULL);
    if (c >= 0) {
        char req[4096];
        size_t got = 0;
        while (got < sizeof(req) - 1) {
            ssize_t n = recv(c, req + got, sizeof(req) - 1 - got, 0);
            if (n <= 0)
                break;
            got += (size_t)n;
            req[got] = '\0';
            if (strstr(req, "\r\n\r\n"))
                break;
        }
        char head[128];
        int hl = snprintf(head, sizeof(head),
                          "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
                          "Content-Length: %zu\r\nConnection: close\r\n\r\n", strlen(body));
        send(c, head, (size_t)hl, 0);
        send(c, body, strlen(body), 0);
        close(c);
    }
    close(fd);
    _exit(0);
}

/* Like serve_once, but reads the whole request: the headers, then exactly
 * Content-Length body bytes. The child exits 0 only if the body it got is
 * exactly `expected`; it gives up after 10 s, so a body that never arrives
 * fails the test instead of hanging it. */
static pid_t serve_checking_body(const char *expected, uint16_t *port) {
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0)
        return -1;
    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    socklen_t len = sizeof(addr);
    if (bind(fd, (struct sockaddr *)&addr, sizeof(addr)) < 0 || listen(fd, 1) < 0 ||
        getsockname(fd, (struct sockaddr *)&addr, &len) < 0) {
        close(fd);
        return -1;
    }
    *port = ntohs(addr.sin_port);

    pid_t pid = fork();
    if (pid != 0) {
        close(fd);
        return pid;
    }

    alarm(10);
    int ok = 0;
    size_t explen = strlen(expected);
    size_t cap = explen + 4096;
    char *req = malloc(cap);
    int c = accept(fd, NULL, NULL);
    if (c >= 0 && req) {
        size_t got = 0;
        char *end = NULL;
        while (!end && got < cap - 1) {
            ssize_t n = recv(c, req + got, cap - 1 - got, 0);
            if (n <= 0)
                break;
            got += (size_t)n;
            req[got] = '\0';
            end = strstr(req, "\r\n\r\n");
        }
        const char *cl = end ? strstr(req, "Content-Length: ") : NULL;
        if (cl && cl < end) {
            size_t want = strtoul(cl + 16, NULL, 10);
            size_t head = (size_t)(end + 4 - req);
            while (got < head + want && got < cap - 1) {
                ssize_t n = recv(c, req + got, cap - 1 - got, 0);
                if (n <= 0)
                    break;
                got += (size_t)n;
            }
            ok = want == explen && got == head + want &&
                 memcmp(req + head, expected, explen) == 0;
        }
        const char *reply = "{\"response\":\"ok\"}";
        char hdr[128];
        int hl = snprintf(hdr, sizeof(hdr),
                          "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
                          "Content-Length: %zu\r\nConnection: close\r\n\r\n", strlen(reply));
        send(c, hdr, (size_t)hl, 0);
        send(c, reply, strlen(reply), 0);
        close(c);
    }
    close(fd);
    _exit(ok ? 0 : 1);
}

static void reap(pid_t pid) {
    if (pid > 0)
        waitpid(pid, NULL, 0);
}

static void test_models_listed_once(void) {
    TEST_SUITE("ebot_fetch_models lists each model once");
    const char *body =
        "{\"models\":[{\"name\":\"eai-tiny\",\"tier\":\"micro\",\"params\":\"1B\"},"
        "{\"name\":\"eai-base\",\"tier\":\"standard\",\"params\":\"7B\"}]}";
    uint16_t port = 0;
    pid_t pid = serve_once(body, &port);
    ASSERT_TRUE(pid > 0, "loopback server started");
    if (pid <= 0)
        return;

    ebot_state_t s;
    ebot_state_init(&s, "127.0.0.1", port);
    int rc = ebot_fetch_models(&s);
    reap(pid);

    ASSERT_EQ(rc, 0, "fetch_models returns 0");
    ASSERT_EQ(s.model_count, 2, "two models in the reply, two listed");
    if (s.model_count >= 2) {
        ASSERT_STR_EQ(s.models[0].name, "eai-tiny", "first model");
        ASSERT_STR_EQ(s.models[1].name, "eai-base", "second model");
        ASSERT_STR_EQ(s.models[1].tier, "standard", "second model's tier");
        ASSERT_STR_EQ(s.models[1].params, "7B", "second model's params");
    }
}

static void test_tools_listed_once(void) {
    TEST_SUITE("ebot_fetch_tools lists each tool once");
    const char *body =
        "{\"tools\":[{\"name\":\"calc\",\"description\":\"Evaluate math\",\"permission\":\"none\"},"
        "{\"name\":\"files\",\"description\":\"Read files\",\"permission\":\"read\"}]}";
    uint16_t port = 0;
    pid_t pid = serve_once(body, &port);
    ASSERT_TRUE(pid > 0, "loopback server started");
    if (pid <= 0)
        return;

    ebot_state_t s;
    ebot_state_init(&s, "127.0.0.1", port);
    int rc = ebot_fetch_tools(&s);
    reap(pid);

    ASSERT_EQ(rc, 0, "fetch_tools returns 0");
    ASSERT_EQ(s.tool_count, 2, "two tools in the reply, two listed");
    if (s.tool_count >= 2) {
        ASSERT_STR_EQ(s.tools[0].name, "calc", "first tool");
        ASSERT_STR_EQ(s.tools[1].name, "files", "second tool");
        ASSERT_STR_EQ(s.tools[1].permission, "read", "second tool's permission");
    }
}

/* An answer with `count` entries under "name", as the server lists models and
 * tools. NULL when out of memory. */
static char *list_of(int count) {
    char *body = malloc((size_t)count * 300 + 32);
    if (!body)
        return NULL;
    int n = sprintf(body, "{\"list\":[");
    for (int i = 0; i < count; i++)
        n += sprintf(body + n, "%s{\"name\":\"entry-%d\",\"about\":\"%0250d\"}", i ? "," : "", i, 0);
    strcpy(body + n, "]}");
    return body;
}

/* 30 entries fit in the 32 slots, but not in the 8 KB response buffer. */
static void test_a_list_that_does_not_fit_is_an_error(void) {
    static const struct { int count, rc, listed; } cases[] = {{12, 0, 12}, {30, -1, 1}};
    TEST_SUITE("a list that does not fit is an error, not a shorter list");
    for (size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
        for (int tools = 0; tools < 2; tools++) {
            char *body = list_of(cases[i].count);
            uint16_t port = 0;
            pid_t pid = body ? serve_once(body, &port) : -1;
            free(body);
            ASSERT_TRUE(pid > 0, "loopback server started");
            if (pid <= 0)
                continue;
            static ebot_state_t s;
            ebot_state_init(&s, "127.0.0.1", port);
            s.model_count = s.tool_count = 1;  /* from an earlier answer */
            int rc = tools ? ebot_fetch_tools(&s) : ebot_fetch_models(&s);
            reap(pid);
            ASSERT_EQ(rc, cases[i].rc, tools ? "fetch_tools" : "fetch_models");
            ASSERT_EQ(tools ? s.tool_count : s.model_count, cases[i].listed,
                      "the whole list, or the one from before");
        }
    }
    char *body = list_of(30);
    uint16_t port = 0;
    pid_t pid = body ? serve_once(body, &port) : -1;
    free(body);
    ASSERT_TRUE(pid > 0, "loopback server started");
    if (pid > 0) {
        static ebot_state_t s;
        ebot_state_init(&s, "127.0.0.1", port);
        int rc = ebot_fetch_status(&s);
        reap(pid);
        ASSERT_EQ(rc, -1, "fetch_status");
    }
}

/* Listen on 127.0.0.1 and fork a child that accepts one connection and never
 * reads from it. With `reset` the child ends the connection with a TCP reset;
 * otherwise it keeps it open until it is killed. Returns the child's pid, or
 * -1. */
static pid_t serve_not_reading(int reset, uint16_t *port) {
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0)
        return -1;
    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    socklen_t len = sizeof(addr);
    if (bind(fd, (struct sockaddr *)&addr, sizeof(addr)) < 0 || listen(fd, 1) < 0 ||
        getsockname(fd, (struct sockaddr *)&addr, &len) < 0) {
        close(fd);
        return -1;
    }
    *port = ntohs(addr.sin_port);

    pid_t pid = fork();
    if (pid != 0) {
        close(fd);
        return pid;
    }

    signal(SIGALRM, SIG_DFL);  /* a test may have its own handler */
    alarm(10);
    int c = accept(fd, NULL, NULL);
    if (c >= 0 && reset) {
        struct linger now = {1, 0};
        setsockopt(c, SOL_SOCKET, SO_LINGER, &now, sizeof(now));
        close(c);
        _exit(0);
    }
    for (;;)
        pause();
}

/* Send `len` times 'a' through `send_fn` and check that the server gets
 * {"key":"aaa..."} unchanged. */
static void check_sent_intact(int (*send_fn)(ebot_state_t *, const char *), const char *key,
                              size_t len) {
    char *msg = malloc(len + 1);
    char *expected = malloc(len + 64);
    ASSERT_TRUE(msg && expected, "test buffers allocated");
    if (!msg || !expected) {
        free(msg);
        free(expected);
        return;
    }
    memset(msg, 'a', len);
    msg[len] = '\0';
    snprintf(expected, len + 64, "{\"%s\":\"%s\"}", key, msg);

    uint16_t port = 0;
    pid_t pid = serve_checking_body(expected, &port);
    ASSERT_TRUE(pid > 0, "loopback server started");
    if (pid > 0) {
        static ebot_state_t s;
        ebot_state_init(&s, "127.0.0.1", port);
        int rc = send_fn(&s, msg);
        int status = 0;
        waitpid(pid, &status, 0);
        ASSERT_EQ(rc, 0, "the request returns 0");
        ASSERT_TRUE(WIFEXITED(status) && WEXITSTATUS(status) == 0,
                    "server received exactly the text that was sent");
    }
    free(msg);
    free(expected);
}

/* 8100: headers and body together used to pass the 8192-byte request buffer,
 * and send() read beyond it. 8200: the body alone used to be cut off at 8191
 * bytes. 1 MiB: more than one send() call takes. */
static void test_long_text_sent_intact(void) {
    static const size_t lens[] = {8100, 8200, 1024 * 1024};
    TEST_SUITE("a long message or prompt is sent intact");
    for (size_t i = 0; i < sizeof(lens) / sizeof(lens[0]); i++) {
        check_sent_intact(ebot_send_message, "message", lens[i]);
        check_sent_intact(ebot_complete, "prompt", lens[i]);
    }
}

/* Send `len` bytes to a server that does not read them. The request must fail
 * within the 10 s that the server lives. */
static void check_request_fails(int reset, size_t len) {
    char *msg = malloc(len + 1);
    uint16_t port = 0;
    pid_t pid = msg ? serve_not_reading(reset, &port) : -1;
    ASSERT_TRUE(pid > 0, "loopback server started");
    if (pid > 0) {
        memset(msg, 'a', len);
        msg[len] = '\0';
        static ebot_state_t s;
        ebot_state_init(&s, "127.0.0.1", port);
        ASSERT_TRUE(s.timeout_ms > 0, "there is a time limit by default");
        if (!reset)
            s.timeout_ms = 300;
        int rc = ebot_send_message(&s, msg);
        int status = 0;
        int alive = waitpid(pid, &status, WNOHANG) == 0;
        if (alive) {
            kill(pid, SIGKILL);
            reap(pid);
        }
        ASSERT_EQ(rc, -1, "send_message returns -1");
        ASSERT_TRUE(!s.connected, "the session is not marked as connected");
        if (!reset)
            ASSERT_TRUE(alive, "the request gave up before the server did");
    }
    free(msg);
}

/* 16 MiB is normally more than the socket buffers hold, so send() meets the
 * reset. Where the buffers hold it all, recv() meets it instead, and the
 * request fails all the same. */
static void test_reset_is_reported(void) {
    TEST_SUITE("a server that ends the connection early makes the request fail");
    check_request_fails(1, 16 * 1024 * 1024);
    check_request_fails(1, 10);
}

/* The long message waits in send(), the short one in recv(). */
static void test_silent_server_times_out(void) {
    TEST_SUITE("a server that neither reads nor answers does not block the client");
    check_request_fails(0, 16 * 1024 * 1024);
    check_request_fails(0, 10);
}

static void on_alarm(int sig) { (void)sig; }

/* A signal ends a send() or recv() early. The next wait must not start the
 * time limit again, or a signal every 20 ms would keep the request alive. */
static void test_signals_do_not_extend_the_time_limit(void) {
    TEST_SUITE("signals do not extend the time limit");
    struct sigaction act, old;
    memset(&act, 0, sizeof(act));
    act.sa_handler = on_alarm;  /* no SA_RESTART */
    sigaction(SIGALRM, &act, &old);
    struct itimerval every = {{0, 20000}, {0, 20000}}, off = {{0, 0}, {0, 0}};
    setitimer(ITIMER_REAL, &every, NULL);
    check_request_fails(0, 16 * 1024 * 1024);
    check_request_fails(0, 10);
    setitimer(ITIMER_REAL, &off, NULL);
    sigaction(SIGALRM, &old, NULL);
}

enum after { CLOSE, RESET, STAY_OPEN };

/* Read the request headers, answer with `response`, then do `after`. */
static pid_t serve_response(const char *response, enum after after, uint16_t *port) {
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0)
        return -1;
    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    socklen_t len = sizeof(addr);
    if (bind(fd, (struct sockaddr *)&addr, sizeof(addr)) < 0 || listen(fd, 1) < 0 ||
        getsockname(fd, (struct sockaddr *)&addr, &len) < 0) {
        close(fd);
        return -1;
    }
    *port = ntohs(addr.sin_port);

    pid_t pid = fork();
    if (pid != 0) {
        close(fd);
        return pid;
    }
    signal(SIGALRM, SIG_DFL);  /* a test may have its own handler */
    alarm(10);
    char req[4096];
    int c = accept(fd, NULL, NULL);
    if (c >= 0 && recv(c, req, sizeof(req), 0) > 0) {
        send(c, response, strlen(response), 0);
        if (after == RESET) {
            usleep(100000);  /* a reset may drop what was not read yet */
            struct linger now = {1, 0};
            setsockopt(c, SOL_SOCKET, SO_LINGER, &now, sizeof(now));
        }
        if (after != STAY_OPEN) {
            /* The request may arrive in two parts; an unread one would turn
             * this close into a reset. */
            if (after == CLOSE) {
                shutdown(c, SHUT_WR);
                while (recv(c, req, sizeof(req), 0) > 0) {}
            }
            close(c);
            _exit(0);
        }
    }
    for (;;)
        pause();
}

#define CHUNKED "HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"

static void test_only_a_complete_answer_counts(void) {
    static const struct { const char *name, *response; enum after after; int rc; } cases[] = {
        {"half an answer, then silence",
         "HTTP/1.1 200 OK\r\nContent-Length: 40\r\n\r\n{\"response\":\"Do not", STAY_OPEN, -1},
        {"half an answer, then a close",
         "HTTP/1.1 200 OK\r\nContent-Length: 40\r\n\r\n{\"response\":\"Do not", CLOSE, -1},
        {"half an answer without a length, then a reset",
         "HTTP/1.1 200 OK\r\n\r\n{\"response\":\"Do not", RESET, -1},
        {"half an answer without a length, then silence",
         "HTTP/1.1 200 OK\r\n\r\n{\"response\":\"Do not", STAY_OPEN, -1},
        {"half of the headers, then a close", "HTTP/1.1 200 OK\r\nContent-Le", CLOSE, -1},
        {"a complete answer on a connection that stays open",
         "HTTP/1.1 200 OK\r\ncontent-length:  17\r\n\r\n{\"response\":\"ok\"}", STAY_OPEN, 0},
        {"an answer without a length, then a close",
         "HTTP/1.1 200 OK\r\n\r\n{\"response\":\"ok\"}", CLOSE, 0},
        {"an answer in one chunk, on a connection that stays open",
         CHUNKED "11\r\n{\"response\":\"ok\"}\r\n0\r\n\r\n", STAY_OPEN, 0},
        {"an answer whose chunks split the text",
         CHUNKED "E;note=x\r\n{\"response\":\"o\r\n3\r\nk\"}\r\n0\r\n\r\n", CLOSE, 0},
        {"chunks count, not the length beside them",
         "HTTP/1.1 200 OK\r\nContent-Length: 5\r\ntransfer-encoding:Chunked\r\n\r\n"
         "11\r\n{\"response\":\"ok\"}\r\n0\r\n\r\n", CLOSE, 0},
        {"chunks that stop after a complete text, then a close",
         CHUNKED "14\r\n{\"response\":\"Do not\"\r\n", CLOSE, -1},
        {"chunks that stop inside a chunk, then a close",
         CHUNKED "40\r\n{\"response\":\"Do not\"", CLOSE, -1},
        {"chunks that stop, then silence",
         CHUNKED "14\r\n{\"response\":\"Do not\"\r\n", STAY_OPEN, -1},
        {"a chunk size that is not a number", CHUNKED "zz\r\nDo not\r\n0\r\n\r\n", CLOSE, -1},
        {"a chunk size that is far too large",
         CHUNKED "ffffffffffffffffffff\r\nDo not\r\n0\r\n\r\n", CLOSE, -1},
    };
    TEST_SUITE("only a complete answer counts");
    for (size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
        uint16_t port = 0;
        pid_t pid = serve_response(cases[i].response, cases[i].after, &port);
        ASSERT_TRUE(pid > 0, "loopback server started");
        if (pid <= 0)
            continue;
        static ebot_state_t s;
        ebot_state_init(&s, "127.0.0.1", port);
        s.timeout_ms = 300;
        int rc = ebot_send_message(&s, "hi");
        kill(pid, SIGKILL);
        reap(pid);
        ASSERT_EQ(rc, cases[i].rc, cases[i].name);
        ASSERT_EQ(s.connected, cases[i].rc == 0, cases[i].name);
        const ebot_message_t *last = &s.messages[s.msg_count - 1];
        ASSERT_TRUE((strcmp(last->text, "ok") == 0) == (cases[i].rc == 0), cases[i].name);
        ASSERT_TRUE(!strstr(last->text, "Do not"), "half an answer is not shown");
    }
}

enum framing { TO_THE_CLOSE, WITH_LENGTH, IN_CHUNKS };

/* Send "hi" and return the reply in the history. The server answers with
 * `len` times 'b' under "response". */
static const char *reply_of_length(size_t len, enum framing framing, int *rc) {
    static ebot_state_t s;
    char *response = malloc(len + 256);
    if (!response)
        return "";
    int n = framing == WITH_LENGTH
        ? sprintf(response, "HTTP/1.1 200 OK\r\nContent-Length: %zu\r\n\r\n{\"response\":\"", len + 15)
        : framing == IN_CHUNKS
        ? sprintf(response, CHUNKED "%zx\r\n{\"response\":\"", len + 15)
        : sprintf(response, "HTTP/1.1 200 OK\r\n\r\n{\"response\":\"");
    memset(response + n, 'b', len);
    strcpy(response + n + len, framing == IN_CHUNKS ? "\"}\r\n0\r\n\r\n" : "\"}");
    uint16_t port = 0;
    pid_t pid = serve_response(response, CLOSE, &port);
    free(response);
    if (pid <= 0)
        return "";
    ebot_state_init(&s, "127.0.0.1", port);
    *rc = ebot_send_message(&s, "hi");
    kill(pid, SIGKILL);
    reap(pid);
    return s.messages[s.msg_count - 1].text;
}

/* 2047 characters fit in the history, and 8191 bytes with the headers in the
 * response buffer. */
static void test_a_long_answer_says_that_it_is_cut_off(void) {
    static const struct { size_t len; int cut; } cases[] = {
        {0, 0}, {2, 0}, {2047, 0}, {2048, 1}, {3000, 1}, {8100, 1}, {8140, 1}, {20000, 1}, {1024 * 1024, 1},
    };
    static const char note[] = "b [cut off: the answer is too long]";
    TEST_SUITE("an answer that is too long says that it is cut off");
    for (size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
        for (enum framing framing = TO_THE_CLOSE; framing <= IN_CHUNKS; framing++) {
            int rc = -1;
            const char *text = reply_of_length(cases[i].len, framing, &rc);
            size_t len = strlen(text);
            ASSERT_EQ(rc, 0, "the start of the answer is kept");
            if (cases[i].cut) {
                ASSERT_EQ(len, 2047, "the history entry is used in full");
                ASSERT_TRUE(len >= strlen(note) && strcmp(text + len - strlen(note), note) == 0,
                            "the reply ends with the note");
            } else {
                ASSERT_EQ(len, cases[i].len, "the whole reply is kept");
                ASSERT_TRUE(!strchr(text, '['), "without a note");
            }
        }
    }
}

int main(void) {
    test_models_listed_once();
    test_tools_listed_once();
    test_a_list_that_does_not_fit_is_an_error();
    test_long_text_sent_intact();
    test_reset_is_reported();
    test_silent_server_times_out();
    test_signals_do_not_extend_the_time_limit();
    test_only_a_complete_answer_counts();
    test_a_long_answer_says_that_it_is_cut_off();
    TEST_EXIT();
}
