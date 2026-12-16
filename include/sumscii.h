#ifndef SUMSCII_H
#define SUMSCII_H

#include <stdint.h>

#define SUMSCII_NUL ((uint8_t)0x00)
#define SUMSCII_LF  ((uint8_t)0x0A)
#define SUMSCII_CR  ((uint8_t)0x0D)
#define SUMSCII_ESC ((uint8_t)0x1B)
#define SUMSCII_SPACE ((uint8_t)0x20)
#define SUMSCII_ZERO ((uint8_t)0x30)
#define SUMSCII_NINE ((uint8_t)0x39)

#define SUMSCII_CONTROL(c) ((uint8_t)(c) < 0x20)
#define SUMSCII_STRUCTURAL(c) ((uint8_t)(c) >= 0x20 && (uint8_t)(c) <= 0x2F)
#define SUMSCII_NUMERAL(c) ((uint8_t)(c) >= 0x30 && (uint8_t)(c) <= 0x39)
#define SUMSCII_CORE(c) ((uint8_t)(c) >= 0x40 && (uint8_t)(c) <= 0xEF)
#define SUMSCII_SYSTEM(c) ((uint8_t)(c) >= 0xF0)
#define SUMSCII_ISSPACE(c) ((uint8_t)(c) == 0x20 || (uint8_t)(c) == 0x09)
#define SUMSCII_ISDIGIT(c) SUMSCII_NUMERAL(c)
#define SUMSCII_ISALPHA(c) SUMSCII_CORE(c)
#define SUMSCII_ISPUNCT(c) SUMSCII_STRUCTURAL(c)

/* Core EnkiOS syllabogram/logogram byte assignments. */
#define SUMSCII_KI     ((uint8_t)0x40)
#define SUMSCII_E2     ((uint8_t)0x41)
#define SUMSCII_ME     ((uint8_t)0x42)
#define SUMSCII_IM     ((uint8_t)0x43)
#define SUMSCII_DINGIR ((uint8_t)0x44)
#define SUMSCII_IGI    ((uint8_t)0x45)
#define SUMSCII_DU     ((uint8_t)0x46)
#define SUMSCII_SID    ((uint8_t)0x47)
#define SUMSCII_SAR    ((uint8_t)0x48)
#define SUMSCII_TIL    ((uint8_t)0x49)
#define SUMSCII_NAM    ((uint8_t)0x4A)
#define SUMSCII_HAL    ((uint8_t)0x4B)
#define SUMSCII_URUK   ((uint8_t)0x4C)
#define SUMSCII_LUGAL  ((uint8_t)0x4D)

#endif
