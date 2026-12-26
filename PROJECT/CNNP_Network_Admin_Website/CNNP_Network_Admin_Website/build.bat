@echo off
if not exist build mkdir build
gcc -std=c11 -Wall -Wextra -O2 src\server.c -o build\cnnp_web.exe -lws2_32
if errorlevel 1 (echo Build failed. Check MinGW-w64 GCC and PATH. & exit /b 1)
echo Build successful: build\cnnp_web.exe
