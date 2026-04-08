/*
 * fmt.c — Format String Vulnerability Demonstration
 * ===================================================
 *
 * PURPOSE:
 *   This program intentionally contains a format string vulnerability
 *   for educational / cybersecurity-lab purposes ONLY.
 *
 * THE VULNERABILITY:
 *   printf(user_input) — the user-controlled string is passed directly
 *   as the *format string* to printf().  An attacker can inject format
 *   specifiers like %x, %s, %n to read/write arbitrary memory.
 *
 * SECURE FIX:
 *   printf("%s", user_input);   // treats input as data, not format
 *
 * COMPILE:
 *   gcc -g -o fmt fmt.c
 *
 * USAGE:
 *   fmt.exe <input_string>
 */

#include <stdio.h>
#include <string.h>

int main(int argc, char *argv[])
{
    char input[256];

    if (argc > 1) {
        /* Take input from command-line argument (used by the GUI) */
        strncpy(input, argv[1], sizeof(input) - 1);
        input[sizeof(input) - 1] = '\0';
    } else {
        /* Interactive mode: read from stdin */
        printf("Enter your name: ");
        fflush(stdout);
        if (fgets(input, sizeof(input), stdin) == NULL) {
            return 1;
        }
        /* Strip trailing newline */
        input[strcspn(input, "\n")] = '\0';
    }

    /*
     * SAFE PART — literal string, no user control over format.
     */
    printf("Hello, ");

    /*
     * ██  VULNERABLE LINE  ██
     *
     * printf(input) uses the user-supplied buffer as the format string.
     *
     *   Normal input   →  "Alice"       →  prints "Alice"
     *   Attack input   →  "%x %x %x"   →  prints hex values from the stack
     *   Dangerous      →  "%n"          →  WRITES to memory (can crash/exploit)
     *
     * WHY IT'S DANGEROUS:
     *   printf expects its first argument to be a trusted format string.
     *   Each %x / %s / %n pops and interprets the next value on the stack.
     *   The attacker controls how many values are read *and* their type.
     */
    printf(input);          /* ← VULNERABLE: user controls the format string */

    printf("\n");
    fflush(stdout);

    return 0;
}
