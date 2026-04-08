@echo off
echo Compiling fmt.c with debug symbols...
gcc -g -o fmt fmt.c
if %ERRORLEVEL% EQU 0 (
    echo Build successful: fmt.exe created.
) else (
    echo Build FAILED.
)
pause
