#include "../include/sumscii.h"
#include "../libsumc/sumc.h"
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static char prompt[] = {SUMSCII_LUGAL, SUMSCII_SPACE,
                        SUMSCII_E2, SUMSCII_SPACE, 0x00};
static char command_igi[] = {SUMSCII_IGI};
static char command_hal[] = {SUMSCII_HAL};
static char result_igi[] = {SUMSCII_IGI};
static char result_unknown[] = {SUMSCII_URUK};

int main(void) {
    char command[256];
    write(STDOUT_FILENO, prompt, 4);
    while (fgets(command, sizeof(command), stdin) != NULL) {
        command[strcspn(command, "\n")] = '\0';
        if (memcmp(command, command_hal, 1) == 0)
            break;
        if (memcmp(command, command_igi, 1) == 0) {
            write(STDOUT_FILENO, result_igi, 1);
            write(STDOUT_FILENO, "\n", 1);
        } else {
            write(STDOUT_FILENO, result_unknown, 1);
            write(STDOUT_FILENO, "\n", 1);
        }
        write(STDOUT_FILENO, prompt, 4);
    }
    return 0;
}
