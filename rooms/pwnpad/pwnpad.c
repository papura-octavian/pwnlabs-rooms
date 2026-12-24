/*
 * PwnPad Pro: the program players download and reverse in the "pwnpad" room.
 *
 * It asks for a user name and a license key and says whether the key is valid.
 * It never builds the valid key itself: it only checks a few relations between
 * the name and the three groups of the key. To pass, a player has to find those
 * relations (in Ghidra, for example) and run them backwards: a key generator.
 *
 * The flag is NOT in this program. The activation portal (app.py) runs the same
 * checks and gives the flag for the name it shows, which is different in every lab.
 *
 * Key format: PWN-AAAA-BBBB-CCCC (each group is 4 hex digits, a 16-bit number).
 * Rules (keep them in sync with app.py):
 *   1. (A ^ 0x1337) == sum of the name's bytes          (16 bits)
 *   2. rotl16(B, 3) == len(name) * 0x101 + name[0]      (16 bits)
 *   3. (A + B + C)  == 0xBEEF                           (16 bits)
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define KEY_LEN 18      /* strlen("PWN-AAAA-BBBB-CCCC") */
#define NAME_MIN 4
#define NAME_MAX 32

/* Remove the trailing newline that fgets keeps. */
static void strip_newline(char *s)
{
    s[strcspn(s, "\r\n")] = '\0';
}

/* Reads 4 hex digits into a 16-bit number. Returns 0 on a non-hex character. */
static int parse_group(const char *s, uint16_t *out)
{
    uint16_t value = 0;

    for (int i = 0; i < 4; i++) {
        char c = s[i];
        int digit;

        if (c >= '0' && c <= '9')
            digit = c - '0';
        else if (c >= 'A' && c <= 'F')
            digit = c - 'A' + 10;
        else if (c >= 'a' && c <= 'f')
            digit = c - 'a' + 10;
        else
            return 0;

        value = (uint16_t)((value << 4) | digit);
    }
    *out = value;
    return 1;
}

/* Splits "PWN-AAAA-BBBB-CCCC" into its three groups. Returns 0 if the format is wrong. */
static int parse_key(const char *key, uint16_t *a, uint16_t *b, uint16_t *c)
{
    if (strlen(key) != KEY_LEN)
        return 0;
    if (memcmp(key, "PWN-", 4) != 0 || key[8] != '-' || key[13] != '-')
        return 0;

    return parse_group(key + 4, a)
        && parse_group(key + 9, b)
        && parse_group(key + 14, c);
}

/* Rotates a 16-bit number left: the bits that fall off the left come back on the right. */
static uint16_t rotl16(uint16_t x, int n)
{
    return (uint16_t)((x << n) | (x >> (16 - n)));
}

static int check_license(const char *name, uint16_t a, uint16_t b, uint16_t c)
{
    uint16_t sum = 0;
    for (const char *p = name; *p; p++)
        sum = (uint16_t)(sum + (unsigned char)*p);

    if ((uint16_t)(a ^ 0x1337) != sum)
        return 0;

    uint16_t target = (uint16_t)(strlen(name) * 0x101 + (unsigned char)name[0]);
    if (rotl16(b, 3) != target)
        return 0;

    if ((uint16_t)(a + b + c) != 0xBEEF)
        return 0;

    return 1;
}

int main(void)
{
    char name[64];
    char key[64];
    uint16_t a, b, c;

    puts("PwnPad Pro 2.4 - license activation");
    puts("-----------------------------------");

    printf("User name: ");
    fflush(stdout);
    if (!fgets(name, sizeof name, stdin))
        return 1;
    strip_newline(name);

    size_t name_len = strlen(name);
    if (name_len < NAME_MIN || name_len > NAME_MAX) {
        puts("The user name must be between 4 and 32 characters.");
        return 1;
    }

    printf("License key: ");
    fflush(stdout);
    if (!fgets(key, sizeof key, stdin))
        return 1;
    strip_newline(key);

    if (!parse_key(key, &a, &b, &c)) {
        puts("Invalid key format.");
        return 1;
    }

    if (!check_license(name, a, b, c)) {
        puts("Activation failed.");
        return 1;
    }

    puts("License activated. Thank you for choosing PwnPad Pro!");
    puts("Enter the same name and key on the activation portal to unlock your copy.");
    return 0;
}
