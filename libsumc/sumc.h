#ifndef SUMC_H
#define SUMC_H

#include "../include/sumscii.h"
#include <stddef.h>

int sum_isalpha(unsigned char c);
int sum_isdigit(unsigned char c);
int sum_isspace(unsigned char c);
int sum_ispunct(unsigned char c);
int sum_atoi(const char *text);
void sum_format_integer(char *buffer, size_t size, int value);
const char *sum_strerror(int error);

#endif
