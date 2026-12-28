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

int main(void) {
    test_models_listed_once();
    test_tools_listed_once();
    test_long_text_sent_intact();
    test_reset_is_reported();
    test_silent_server_times_out();
    TEST_EXIT();
}
