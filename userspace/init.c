#define _GNU_SOURCE

#include <errno.h>
#include <fcntl.h>
#include <linux/reboot.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void) {
    char *const arguments[] = {"/bin/uruk-sh", NULL};
    if (mount("devtmpfs", "/dev", "devtmpfs", 0, NULL) < 0)
        _exit(1);

    int console = open("/dev/console", O_RDWR);
    if (console < 0)
        _exit(1);

    for (int descriptor = STDIN_FILENO; descriptor <= STDERR_FILENO; ++descriptor) {
        if (dup2(console, descriptor) < 0)
            _exit(1);
    }
    if (console > STDERR_FILENO)
        close(console);

    static const char error[] = "EnkiOS: unable to start shell\n";
    pid_t child = fork();
    if (child == 0) {
        execv(arguments[0], arguments);
        (void)write(STDERR_FILENO, error, sizeof(error) - 1);
        _exit(127);
    }
    if (child < 0) {
        (void)write(STDERR_FILENO, error, sizeof(error) - 1);
    } else {
        int status;
        while (waitpid(child, &status, 0) < 0) {
            if (errno == EINTR)
                continue;
            (void)write(STDERR_FILENO, error, sizeof(error) - 1);
            break;
        }
    }
    sync();
    (void)reboot(LINUX_REBOOT_CMD_POWER_OFF);
    for (;;)
        pause();
}
