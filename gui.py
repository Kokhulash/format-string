"""
gui.py  —  Format String Attack Demonstrator
=============================================
A dark-themed tkinter GUI that lets a user send payloads to a vulnerable
C program (fmt.exe) and observe the output.

Run:  python gui.py
"""

import os
import subprocess
import tkinter as tk
from tkinter import ttk, font as tkfont

# ──────────────────────────────────────────────────────
#  Colour palette  (dark / cybersecurity aesthetic)
# ──────────────────────────────────────────────────────
BG           = "#0d1117"
BG_CARD      = "#161b22"
BG_INPUT     = "#1c2333"
FG           = "#c9d1d9"
FG_DIM       = "#8b949e"
ACCENT       = "#58a6ff"
ACCENT_HOVER = "#79c0ff"
GREEN        = "#3fb950"
RED          = "#f85149"
ORANGE       = "#d29922"
YELLOW       = "#e3b341"
BORDER       = "#30363d"
HIGHLIGHT    = "#1f6feb"

FONT_FAMILY  = "Consolas"
FONT_MONO    = (FONT_FAMILY, 11)
FONT_HEADING = (FONT_FAMILY, 13, "bold")
FONT_SMALL   = (FONT_FAMILY, 10)
FONT_TITLE   = (FONT_FAMILY, 18, "bold")

# Path to compiled binary (same directory as this script)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FMT_EXE  = os.path.join(BASE_DIR, "fmt.exe")


# ══════════════════════════════════════════════════════
#  Preset payloads
# ══════════════════════════════════════════════════════
PRESETS = [
    ("Normal Input",            "Alice",                    GREEN,
     "Safe — prints the name literally."),
    ("Stack Leak (4 words)",    "%x %x %x %x",             RED,
     "Reads 4 values from the stack in hexadecimal."),
    ("Stack Leak (8 words)",    "%x %x %x %x %x %x %x %x", RED,
     "Reads 8 values — deeper into the stack."),
    ("Pointer Leak (%p)",       "%p %p %p %p",              ORANGE,
     "Prints raw pointer addresses from the stack."),
    ("String Read (%s)",        "%s",                       RED,
     "Interprets the next stack word as a char* — may crash!"),
    ("Mixed Attack",            "AAA_%x_%x_%x_%x",          ORANGE,
     "Combines literal text with format specifiers."),
]

# ══════════════════════════════════════════════════════
#  Info / Reference text
# ══════════════════════════════════════════════════════
EXPLANATION_TEXT = """\
┌─────────────────────────────────────────────────┐
│         FORMAT STRING VULNERABILITY             │
└─────────────────────────────────────────────────┘

WHAT IS IT?
  A format string vulnerability occurs when a program
  passes user-controlled input directly as the format
  string to printf() or similar functions.

WHY IS printf(input) DANGEROUS?
  printf() interprets its first argument as a format
  string. Any %-specifiers are treated as instructions
  to read (or write!) values from the stack.

  ✓  printf("%s", input);   → SAFE: input is data
  ✗  printf(input);         → DANGEROUS: input is code

HOW %x READS STACK MEMORY
  Each %x in the format string tells printf to pop
  the next 4-byte word from the stack and print it
  as hexadecimal. The attacker can read local variables,
  return addresses, canaries, and more.

    Input:   %x %x %x %x
    Output:  6e694f00 40200a 7ffe3c1 1

  These hex values ARE memory contents that were never
  meant to be disclosed.

ABOUT %n (write primitive)
  %n writes the number of characters printed so far
  into the memory address pointed to by the next stack
  argument. This can be leveraged to overwrite return
  addresses, GOT entries, or function pointers — giving
  the attacker arbitrary code execution.

  ⚠  We do NOT demonstrate %n in this lab to avoid
     accidental damage.

IMPACT
  • Information Disclosure (stack / heap leak)
  • Denial of Service (crash via %s / %n)
  • Arbitrary Read / Write (with crafted payloads)
  • Remote Code Execution (chained with %n)
"""

GDB_TEXT = """\
┌─────────────────────────────────────────────────┐
│          DEBUGGING WITH GDB                     │
└─────────────────────────────────────────────────┘

1. Start GDB with the binary:
      gdb ./fmt

2. Set a breakpoint on printf:
      (gdb) break printf

3. Run with attack input:
      (gdb) run "%x %x %x %x"

4. When the breakpoint hits, inspect the stack:
      (gdb) x/10x $rsp
   This shows 10 hex words starting at the stack
   pointer — the same values %x would read.

5. Step through:
      (gdb) continue

6. Examine format string argument:
      (gdb) x/s $rdi
   ($rdi holds the first argument on x86-64)

7. Inspect local buffer:
      (gdb) x/64bx &input
   Shows the raw bytes of the input buffer.

TIP:  Compile with  gcc -g -o fmt fmt.c
      for full debug symbols.
"""

DEFENSE_TEXT = """\
┌─────────────────────────────────────────────────┐
│              DEFENSE & MITIGATIONS              │
└─────────────────────────────────────────────────┘

1. SECURE CODING FIX
   Replace:   printf(input);
   With:      printf("%s", input);

   This treats the user string as DATA, not as a
   format specification.

2. COMPILER WARNINGS
   Compile with format-string safety flags:

      gcc -Wformat -Werror=format-security -o fmt fmt.c

   -Wformat
       Warns when format arguments don't match.
   -Werror=format-security
       Promotes format-security warnings to errors,
       so printf(variable) won't compile.

3. FORTIFY_SOURCE
      gcc -D_FORTIFY_SOURCE=2 -O2 -o fmt fmt.c

   Enables runtime checks that can detect some
   format string exploits.

4. ASLR  (Address Space Layout Randomization)
   Randomises memory layout so leaked addresses are
   less useful. Enabled by default on modern Linux.

5. STATIC ANALYSIS TOOLS
   • cppcheck --enable=all fmt.c
   • clang --analyze fmt.c
   These catch printf(variable) at build time.
"""


# ══════════════════════════════════════════════════════
#  Application
# ══════════════════════════════════════════════════════
class FormatStringApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Format String Attack Lab")
        self.configure(bg=BG)
        self.geometry("1080x780")
        self.minsize(900, 650)

        # ── Styles ──────────────────────────────────
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=BG, foreground=FG, font=FONT_MONO)
        style.configure("TFrame",    background=BG)
        style.configure("TLabel",    background=BG, foreground=FG, font=FONT_MONO)
        style.configure("TButton",   background=ACCENT, foreground="#ffffff",
                         font=FONT_HEADING, padding=(16, 8))
        style.map("TButton",
                  background=[("active", ACCENT_HOVER), ("disabled", BORDER)])
        style.configure("Card.TFrame", background=BG_CARD, relief="flat")

        # Tab style
        style.configure("TNotebook",        background=BG, borderwidth=0)
        style.configure("TNotebook.Tab",    background=BG_CARD, foreground=FG_DIM,
                         font=FONT_SMALL, padding=(14, 6))
        style.map("TNotebook.Tab",
                  background=[("selected", HIGHLIGHT)],
                  foreground=[("selected", "#ffffff")])

        self._build_ui()

    # ─────────────────────────────────────────────────
    def _build_ui(self):
        # Title bar
        title_frame = tk.Frame(self, bg=BG, pady=10)
        title_frame.pack(fill="x")
        tk.Label(title_frame, text="🛡️  Format String Attack Lab",
                 font=FONT_TITLE, bg=BG, fg=ACCENT).pack(side="left", padx=20)
        tk.Label(title_frame, text="Cybersecurity Demonstration",
                 font=FONT_SMALL, bg=BG, fg=FG_DIM).pack(side="left", padx=6)

        # Main paned window — left (controls) | right (reference)
        pane = tk.PanedWindow(self, orient="horizontal", bg=BORDER,
                              sashwidth=4, sashrelief="flat")
        pane.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        # ── LEFT PANEL ──────────────────────────────
        left = tk.Frame(pane, bg=BG)
        pane.add(left, width=540)

        # Input section
        input_card = tk.Frame(left, bg=BG_CARD, bd=0, highlightthickness=1,
                              highlightbackground=BORDER)
        input_card.pack(fill="x", padx=6, pady=(6, 4))

        tk.Label(input_card, text="PAYLOAD INPUT", font=FONT_HEADING,
                 bg=BG_CARD, fg=ACCENT).pack(anchor="w", padx=14, pady=(10, 2))

        entry_row = tk.Frame(input_card, bg=BG_CARD)
        entry_row.pack(fill="x", padx=14, pady=(4, 10))

        self.input_var = tk.StringVar(value="Alice")
        self.entry = tk.Entry(entry_row, textvariable=self.input_var,
                              font=FONT_MONO, bg=BG_INPUT, fg=FG,
                              insertbackground=ACCENT, relief="flat",
                              highlightthickness=1, highlightcolor=ACCENT,
                              highlightbackground=BORDER, bd=6)
        self.entry.pack(side="left", fill="x", expand=True, ipady=4)
        self.entry.bind("<Return>", lambda e: self._run())

        run_btn = tk.Button(entry_row, text="▶  RUN", font=FONT_HEADING,
                            bg=ACCENT, fg="#ffffff", activebackground=ACCENT_HOVER,
                            activeforeground="#ffffff", relief="flat", bd=0,
                            cursor="hand2", padx=18, pady=4,
                            command=self._run)
        run_btn.pack(side="left", padx=(10, 0))

        # Preset buttons
        preset_card = tk.Frame(left, bg=BG_CARD, highlightthickness=1,
                               highlightbackground=BORDER)
        preset_card.pack(fill="x", padx=6, pady=4)

        tk.Label(preset_card, text="EXAMPLE PAYLOADS", font=FONT_HEADING,
                 bg=BG_CARD, fg=ACCENT).pack(anchor="w", padx=14, pady=(10, 4))

        for name, payload, color, hint in PRESETS:
            row = tk.Frame(preset_card, bg=BG_CARD)
            row.pack(fill="x", padx=14, pady=2)

            btn = tk.Button(row, text=f"  {name}", font=FONT_SMALL,
                            bg=BG_INPUT, fg=color, activebackground=BORDER,
                            activeforeground=color, relief="flat", bd=0,
                            anchor="w", cursor="hand2", padx=8, pady=2,
                            command=lambda p=payload: self._set_payload(p))
            btn.pack(side="left")

            tk.Label(row, text=payload, font=FONT_SMALL,
                     bg=BG_CARD, fg=FG_DIM).pack(side="right", padx=8)

        # Small spacer
        tk.Frame(preset_card, bg=BG_CARD, height=8).pack()

        # Output display
        output_card = tk.Frame(left, bg=BG_CARD, highlightthickness=1,
                               highlightbackground=BORDER)
        output_card.pack(fill="both", expand=True, padx=6, pady=4)

        tk.Label(output_card, text="PROGRAM OUTPUT", font=FONT_HEADING,
                 bg=BG_CARD, fg=GREEN).pack(anchor="w", padx=14, pady=(10, 2))

        self.output_text = tk.Text(output_card, font=FONT_MONO,
                                   bg="#0b0e14", fg=GREEN, relief="flat",
                                   wrap="word", bd=10, state="disabled",
                                   insertbackground=GREEN,
                                   selectbackground=HIGHLIGHT)
        self.output_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Tag for colouring
        self.output_text.tag_configure("safe",   foreground=GREEN)
        self.output_text.tag_configure("attack", foreground=RED)
        self.output_text.tag_configure("warn",   foreground=ORANGE)
        self.output_text.tag_configure("info",   foreground=FG_DIM)
        self.output_text.tag_configure("cmd",    foreground=YELLOW)

        # Status bar
        self.status_var = tk.StringVar(value="Ready — enter a payload and click RUN")
        tk.Label(left, textvariable=self.status_var, font=FONT_SMALL,
                 bg=BG, fg=FG_DIM, anchor="w").pack(fill="x", padx=10, pady=(2, 4))

        # ── RIGHT PANEL (tabs) ──────────────────────
        right = tk.Frame(pane, bg=BG)
        pane.add(right, width=480)

        notebook = ttk.Notebook(right)
        notebook.pack(fill="both", expand=True, padx=4, pady=4)

        # Tab helper
        def _add_tab(parent, title, content):
            frame = tk.Frame(parent, bg=BG_CARD)
            txt = tk.Text(frame, font=FONT_SMALL, bg=BG_CARD, fg=FG,
                          wrap="word", relief="flat", bd=14, state="normal",
                          selectbackground=HIGHLIGHT)
            txt.insert("1.0", content)
            txt.configure(state="disabled")
            txt.pack(fill="both", expand=True)
            parent.add(frame, text=f"  {title}  ")

        _add_tab(notebook, "📖 Explanation",   EXPLANATION_TEXT)
        _add_tab(notebook, "🐛 GDB Debugging", GDB_TEXT)
        _add_tab(notebook, "🛡️ Defense",        DEFENSE_TEXT)

        # ── Source Code tab ──────────────────────
        src_frame = tk.Frame(notebook, bg=BG_CARD)
        src_txt = tk.Text(src_frame, font=FONT_SMALL, bg=BG_CARD, fg=FG,
                          wrap="word", relief="flat", bd=14, state="normal",
                          selectbackground=HIGHLIGHT)
        try:
            with open(os.path.join(BASE_DIR, "fmt.c"), "r", encoding="utf-8", errors="replace") as f:
                src_txt.insert("1.0", f.read())
        except FileNotFoundError:
            src_txt.insert("1.0", "(fmt.c not found — place it next to gui.py)")
        src_txt.configure(state="disabled")
        src_txt.pack(fill="both", expand=True)
        notebook.add(src_frame, text="  📝 Source Code  ")

    # ─────────────────────────────────────────────────
    def _set_payload(self, payload):
        self.input_var.set(payload)
        self.entry.focus_set()
        self.entry.icursor(tk.END)

    # ─────────────────────────────────────────────────
    def _run(self):
        payload = self.input_var.get()
        if not payload:
            self.status_var.set("⚠  Enter a payload first.")
            return

        if not os.path.isfile(FMT_EXE):
            self._append_output(f"ERROR: {FMT_EXE} not found.\n"
                                "Compile first:  gcc -g -o fmt fmt.c\n", "warn")
            self.status_var.set("⚠  Binary not found — compile fmt.c first.")
            return

        is_attack = any(s in payload for s in ["%x", "%s", "%p", "%n", "%d"])
        tag = "attack" if is_attack else "safe"
        label = "ATTACK" if is_attack else "NORMAL"

        self._append_output(f"─── [{label}] payload: {payload} ───\n", "cmd")
        self._append_output(f"> fmt.exe \"{payload}\"\n", "info")

        try:
            result = subprocess.run(
                [FMT_EXE, payload],
                capture_output=True, text=True, timeout=5
            )
            stdout = result.stdout or ""
            stderr = result.stderr or ""

            if stdout:
                self._append_output(stdout + "\n", tag)
            if stderr:
                self._append_output(f"STDERR: {stderr}\n", "warn")
            if result.returncode != 0:
                self._append_output(
                    f"(process exited with code {result.returncode})\n", "warn")

            self.status_var.set(f"✓  Executed — exit code {result.returncode}")
        except subprocess.TimeoutExpired:
            self._append_output("(timed out after 5 s)\n", "warn")
            self.status_var.set("⚠  Process timed out.")
        except Exception as exc:
            self._append_output(f"ERROR: {exc}\n", "warn")
            self.status_var.set(f"⚠  Error: {exc}")

    # ─────────────────────────────────────────────────
    def _append_output(self, text, tag="safe"):
        self.output_text.configure(state="normal")
        self.output_text.insert("end", text, tag)
        self.output_text.see("end")
        self.output_text.configure(state="disabled")


# ══════════════════════════════════════════════════════
if __name__ == "__main__":
    app = FormatStringApp()
    app.mainloop()
