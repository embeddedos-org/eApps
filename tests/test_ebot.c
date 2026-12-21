// SPDX-License-Identifier: MIT
// eBot client tests: list parsing against a canned loopback HTTP server.
// POSIX only (fork + BSD sockets); tests/CMakeLists.txt builds it on UNIX.
#include "eapps_test.h"
#include "ebot.h"

#include <arpa/inet.h>
#include <netinet/in.h>
#include <sys/socket.h>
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

static void reap(pid_t pid) {
    if (pid > 0)
        waitpid(pid, NULL, 0);
}

/* Like serve_once, but also reads the request body (Content-Length bytes)
 * and writes it to `out_fd`, so the test can check what was sent. */
static pid_t serve_capturing(const char *body, uint16_t *port, int out_fd) {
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
        static char req[16384];
        size_t got = 0;
        char *end = NULL;
        while (!end && got < sizeof(req) - 1) {
            ssize_t n = recv(c, req + got, sizeof(req) - 1 - got, 0);
            if (n <= 0)
                break;
            got += (size_t)n;
            req[got] = '\0';
            end = strstr(req, "\r\n\r\n");
        }
        const char *cl = strstr(req, "Content-Length: ");
        if (end && cl && cl < end) {
            size_t want = strtoul(cl + 16, NULL, 10);
            size_t head = (size_t)(end + 4 - req);
            while (got < head + want && got < sizeof(req) - 1) {
                ssize_t n = recv(c, req + got, sizeof(req) - 1 - got, 0);
                if (n <= 0)
                    break;
                got += (size_t)n;
            }
            if (write(out_fd, req + head, got - head) < 0)
                _exit(1);
        }
        char hdr[128];
        int hl = snprintf(hdr, sizeof(hdr),
                          "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
                          "Content-Length: %zu\r\nConnection: close\r\n\r\n", strlen(body));
        send(c, hdr, (size_t)hl, 0);
        send(c, body, strlen(body), 0);
        close(c);
    }
    close(fd);
    _exit(0);
}

/* Run `send` against a capturing server and return the request body it got. */
static void capture_request_body(int (*send_fn)(ebot_state_t *, const char *),
                                 const char *text, char *out, size_t out_len) {
    out[0] = '\0';
    int fds[2];
    if (pipe(fds) < 0)
        return;
    uint16_t port = 0;
    pid_t pid = serve_capturing("{\"response\":\"ok\"}", &port, fds[1]);
    close(fds[1]);
    if (pid > 0) {
        static ebot_state_t s;
        ebot_state_init(&s, "127.0.0.1", port);
        send_fn(&s, text);
        reap(pid);
        size_t got = 0;
        ssize_t n;
        while (got < out_len - 1 && (n = read(fds[0], out + got, out_len - 1 - got)) > 0)
            got += (size_t)n;
        out[got] = '\0';
    }
    close(fds[0]);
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

/* The message and prompt were put into the JSON body unescaped, so a quote
 * or a backslash in them made the request invalid JSON. */
static void test_request_body_escaped(void) {
    TEST_SUITE("chat message and prompt are escaped in the JSON body");
    char got[1024];

    capture_request_body(ebot_send_message, "say \"hi\"\\ please", got, sizeof(got));
    ASSERT_STR_EQ(got, "{\"message\":\"say \\\"hi\\\"\\\\ please\"}",
                  "quote and backslash in a chat message are escaped");

    capture_request_body(ebot_send_message, "a\nb\tc\rd\be\ff\x01g", got, sizeof(got));
    ASSERT_STR_EQ(got, "{\"message\":\"a\\nb\\tc\\rd\\be\\ff\\u0001g\"}",
                  "control characters in a chat message are escaped");

    capture_request_body(ebot_complete, "a \"b\" \\c\n", got, sizeof(got));
    ASSERT_STR_EQ(got, "{\"prompt\":\"a \\\"b\\\" \\\\c\\n\"}",
                  "quote, backslash and newline in a prompt are escaped");

    capture_request_body(ebot_send_message, "caf\xc3\xa9", got, sizeof(got));
    ASSERT_STR_EQ(got, "{\"message\":\"caf\xc3\xa9\"}", "UTF-8 is sent as is");
}

int main(void) {
    test_models_listed_once();
    test_tools_listed_once();
    test_request_body_escaped();
    TEST_EXIT();
}
