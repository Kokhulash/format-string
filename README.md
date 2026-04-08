# 🛡️ Format String Attack — Cybersecurity Lab

A minimal, self-contained cybersecurity demonstration project showing how **format string vulnerabilities** in C programs can leak stack memory — with a dark-themed GUI to make it visual and interactive.

![Risk Level](https://img.shields.io/badge/Risk-Educational%20Only-orange)

---

## 📁 Project Structure

```
CRypto/
├── fmt.c          # Vulnerable C program (intentional)
├── fmt.exe        # Compiled binary  (after build)
├── gui.py         # Python tkinter GUI
├── build.bat      # One-click compilation
└── README.md      # This file
```

---

## 🚀 Quick Start

### 1. Compile the vulnerable program
```bash
gcc -g -o fmt fmt.c
```
Or double-click **`build.bat`**.

### 2. Launch the GUI
```bash
python gui.py
```

### 3. Try these inputs

| Input | Type | What Happens |
|---|---|---|
| `Alice` | Normal | Prints `Hello, Alice` |
| `%x %x %x %x` | Attack | Leaks 4 stack words as hex |
| `%x %x %x %x %x %x %x %x` | Attack | Leaks 8 stack words |
| `%p %p %p %p` | Attack | Leaks raw pointer addresses |
| `%s` | Dangerous | May crash or print garbage |

---

## 🔍 What Is a Format String Vulnerability?

### The Vulnerable Code
```c
char input[256];
scanf("%s", input);
printf(input);          // ← VULNERABLE!
```

### Why Is `printf(input)` Dangerous?

`printf()` interprets its **first argument** as a *format string*. Every `%`-specifier tells it to read the next value from the stack:

| Specifier | Action |
|-----------|--------|
| `%x` | Pop 4 bytes from stack, print as hex |
| `%s` | Pop a pointer, print the string it points to |
| `%p` | Pop and print a raw pointer address |
| `%n` | **Write** the count of chars printed so far into memory |

When the user controls the format string, they control **what and how much** data is read from (or written to) the stack.

### The Secure Fix
```c
printf("%s", input);    // ← SAFE: input is treated as data
```

---

## 🐛 Debugging with GDB

```bash
gdb ./fmt
```

```gdb
(gdb) break printf
(gdb) run "%x %x %x %x"

# When breakpoint hits:
(gdb) x/10x $rsp        # Inspect 10 hex words on the stack
(gdb) x/s $rdi           # View the format string argument
(gdb) x/64bx &input      # Dump the raw input buffer

(gdb) continue
```

The hex values printed by `x/10x $rsp` are the **same values** that `%x` reads — proving the stack leak.

---

## 🛡️ Defense & Mitigations

### 1. Fix the Code
```c
printf("%s", input);
```

### 2. Compiler Flags
```bash
gcc -Wformat -Werror=format-security -o fmt fmt.c
```

| Flag | Effect |
|------|--------|
| `-Wformat` | Warns on format argument mismatches |
| `-Werror=format-security` | Makes `printf(variable)` a compile error |
| `-D_FORTIFY_SOURCE=2` | Runtime format string checks |

### 3. OS-Level Protections
- **ASLR** — randomizes memory layout (default on modern systems)
- **Stack canaries** — detect stack smashing

### 4. Static Analysis
```bash
cppcheck --enable=all fmt.c
clang --analyze fmt.c
```

---

## ⚠️ Disclaimer

This project is **strictly for educational purposes**. The vulnerable program is intentionally insecure to demonstrate format string attacks in a controlled environment. **Do not** use these techniques on systems you do not own or have explicit authorization to test.

---

## 📚 References

- [OWASP — Format String Attack](https://owasp.org/www-community/attacks/Format_string_attack)
- [CWE-134: Use of Externally-Controlled Format String](https://cwe.mitre.org/data/definitions/134.html)
- [man 3 printf](https://man7.org/linux/man-pages/man3/printf.3.html)
