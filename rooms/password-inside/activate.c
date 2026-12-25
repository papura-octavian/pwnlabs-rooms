/* A tiny activation check. The password is compared right here in the program, so it is also inside the
 * file the user downloads. That is the whole lesson of the room: a secret in a program is not a secret. */
#include <stdio.h>
#include <string.h>

int main(void) {
    char input[64];
    /* The license key for Marlin Draw 3. Printed nowhere; checked here. */
    const char *key = "the-license-key-of-this-lab-goes-here"; /* app.py writes another one into every lab */

    printf("Marlin Draw 3 - activation\n");
    printf("Enter your license key: ");
    fflush(stdout);
    if (!fgets(input, sizeof(input), stdin)) {
        return 1;
    }
    input[strcspn(input, "\r\n")] = '\0';

    if (strcmp(input, key) == 0) {
        printf("Thank you! Marlin Draw 3 is now activated.\n");
        printf("Type this key on the room page to get your flag.\n");
    } else {
        printf("Sorry, that key is not valid.\n");
    }
    return 0;
}
