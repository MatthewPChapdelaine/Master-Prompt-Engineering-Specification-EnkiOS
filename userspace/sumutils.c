#include "../include/sumscii.h"
#include "../libsumc/sumc.h"
#include <dirent.h>
#include <stdio.h>

int main(int argc, char **argv) {
    if (argc < 2) {
        puts("igi");
        return 0;
    }
    DIR *directory = opendir(argv[1]);
    if (!directory) {
        puts("ENOENT");
        return 1;
    }
    struct dirent *entry;
    while ((entry = readdir(directory)) != NULL)
        puts(entry->d_name);
    closedir(directory);
    return 0;
}
