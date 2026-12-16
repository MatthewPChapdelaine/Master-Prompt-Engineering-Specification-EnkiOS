#include "sumc.h"

#include <errno.h>

int sum_isalpha(unsigned char c) {
    return SUMSCII_ISALPHA(c);
}

int sum_isdigit(unsigned char c) {
    return SUMSCII_ISDIGIT(c);
}

int sum_isspace(unsigned char c) {
    return SUMSCII_ISSPACE(c);
}

int sum_ispunct(unsigned char c) {
    return SUMSCII_ISPUNCT(c);
}

int sum_atoi(const char *text) {
    int value = 0;
    while (*text) {
        unsigned char c = (unsigned char)*text++;
        if (!sum_isdigit(c))
            break;
        value = value * 10 + (int)(c - SUMSCII_ZERO);
    }
    return value;
}

void sum_format_integer(char *buffer, size_t size, int value) {
    char digits[32];
    size_t count = 0;
    unsigned int magnitude;

    if (value < 0) {
        if (size == 0)
            return;
        buffer[0] = (char)0x2D;
        if (size > 1)
            buffer[1] = '\0';
        return;
    }
    magnitude = (unsigned int)value;
    if (magnitude == 0)
        digits[count++] = (char)SUMSCII_ZERO;
    while (magnitude != 0) {
        digits[count++] = (char)(SUMSCII_ZERO + magnitude % 10);
        magnitude /= 10;
    }
    if (size == 0)
        return;
    size_t written = 0;
    while (count > 0 && written + 1 < size)
        buffer[written++] = digits[--count];
    buffer[written] = '\0';
}

const char *sum_strerror(int error) {
    switch (error) {
    case ENOENT:
        return "\xF0\xF1\xF2";
    case EACCES:
        return "\xF3\xF4\xF5";
    case EINVAL:
        return "\xF6\xF7\xF8";
    default:
        return "\xF9\xFA\xFB";
    }
}
