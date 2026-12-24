/* A sample from a sandbox. It is HARMLESS: in this training build it does nothing at all. Its only interest
 * is the address it would have called home to, which it keeps packed so that "strings" cannot read it.
 *
 * The config is one record: the magic "PKL1", then a one-byte key, then the length, then the address with
 * every byte XORed by the key. Unpack it to see where it points. */
#include <stdio.h>

static const unsigned char config[] = {80,75,76,49,90,30,56,63,59,57,53,52,116,52,51,61,50,46,119,50,59,40,56,53,40,119,57,104,116,63,34,59,55,42,54,63};

int main(void) {
    /* A real sample would decode this and open a connection. This build does not: it is for study only. */
    printf("night-harbor sample (training build)\n");
    printf("Beacon is disabled. Nothing is sent anywhere.\n");
    (void)config;
    return 0;
}
