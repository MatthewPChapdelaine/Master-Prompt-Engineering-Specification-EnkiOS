#include "../include/sumscii.h"
#include "../libsumc/sumc.h"
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static char prompt[] = {0x40, 0x20, 0x21, 0x20, 0x00};
static char command_igi[] = {0x49, 0x47, 0x49};
static char command_hal[] = {0x48, 0x41, 0x4C};
static char result_igi[] = {0x49, 0x47, 0x49};
static char result_unknown[] = {0x55, 0x52, 0x55, 0x4B};

int main(void) {
    char command[256];
    write(STDOUT_FILENO, prompt, 4);
    while (fgets(command, sizeof(command), stdin) != NULL) {
        command[strcspn(command, "\n")] = '\0';
        if (memcmp(command, command_hal, 3) == 0)
            break;
        if (memcmp(command, command_igi, 3) == 0) {
            write(STDOUT_FILENO, result_igi, 3);
            write(STDOUT_FILENO, "\n", 1);
            continue;
        }
        write(STDOUT_FILENO, result_unknown, 4);
        write(STDOUT_FILENO, "\n", 1);
        write(STDOUT_FILENO, prompt, 4);
    }
    return 0;
}
