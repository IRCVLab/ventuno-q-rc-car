using System;
using System.Diagnostics;
using System.IO;
using System.Threading;

static class VentunoReconnect {
    static void Main() {
        bool first;
        using (var guard = new Mutex(true, @"Local\VentunoQ-SSH-Reconnect", out first)) {
            if (!first) return;
            var info = new ProcessStartInfo {
                FileName = Path.Combine(Environment.SystemDirectory, @"OpenSSH\ssh.exe"),
                Arguments = "-N -T -o BatchMode=yes -o ConnectionAttempts=1 -o ClearAllForwardings=yes -o ExitOnForwardFailure=yes ventunoq",
                UseShellExecute = false,
                CreateNoWindow = true,
                WindowStyle = ProcessWindowStyle.Hidden,
                RedirectStandardInput = true,
                RedirectStandardError = true,
                RedirectStandardOutput = true
            };
            for (;;) {
                try {
                    using (var child = Process.Start(info)) {
                        child.StandardInput.Close();
                        child.BeginErrorReadLine();
                        child.BeginOutputReadLine();
                        child.WaitForExit();
                    }
                } catch (System.ComponentModel.Win32Exception) {}
                Thread.Sleep(12000);
            }
        }
    }
}
