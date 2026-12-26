# CNNP Network Administration Platform — Website UI

A responsive website dashboard for your CNNP project. This package contains the website frontend and a small C-based local web server.

## Requirements
- Windows 10/11
- MinGW-w64 GCC available in PowerShell (`gcc --version`)

## Run
1. Extract the ZIP and open the `CNNP_Network_Admin_Website` folder in VS Code.
2. Open Terminal → New Terminal.
3. Run `.uild.bat`
4. Run `.uild\cnnp_web.exe`
5. Open `http://localhost:8080` in Chrome or Edge.

Keep the terminal open while using the website. Press Ctrl+C to stop it.

## Included website sections
- Overview dashboard
- Devices and interfaces (Windows `ipconfig`)
- Performance (ping and TCP connection tests)
- Troubleshooting (DNS lookup and traceroute)
- Security (single authorized TCP port check)
- CSV report download

This is a local demonstration starter. Use tests only on systems you own or are authorized to test. Do not expose the server to the public internet. Add authentication and stronger security before any multi-user deployment.
