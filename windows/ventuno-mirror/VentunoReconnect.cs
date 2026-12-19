using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Threading;

static class VentunoReconnect {
    static readonly string folder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        @"IRCVLab\VentunoDiagnostics");
    static readonly string path = Path.Combine(folder, "drive.jsonl");
    static StreamWriter writer;

    static void Save(string record) {
        try {
            if (writer != null && writer.BaseStream.Length >= 8*1024*1024) {
                writer.Dispose(); writer=null;
            }
            if (writer == null) {
                Directory.CreateDirectory(folder);
                if (File.Exists(path) && new FileInfo(path).Length >= 8*1024*1024) {
                    for(int i=3; i>0; --i) {
                        string prior = i==1 ? path : path+"."+(i-1);
                        if (!File.Exists(prior)) continue;
                        File.Delete(path+"."+i);
                        File.Move(prior,path+"."+i);
                    }
                }
                writer = new StreamWriter(new FileStream(path,FileMode.Append,FileAccess.Write,FileShare.ReadWrite),
                    new UTF8Encoding(false));
                writer.AutoFlush = true;
            }
            writer.WriteLine("{\"pc_utc\":\""+DateTime.UtcNow.ToString("o")+"\",\"data\":"+record+"}");
        } catch (IOException) {writer=null;}
          catch (UnauthorizedAccessException) {writer=null;}
    }

    // Preserve the tail separately so idle heartbeats cannot overwrite a disconnect.
    static void Snapshot() {
        try {
            if (writer == null) return;
            writer.Flush();
            string output = Path.Combine(folder, "disconnect-" + DateTime.UtcNow.ToString("yyyyMMdd-HHmmss-fff") + ".jsonl");
            using (var source = new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.ReadWrite)) {
                if (source.Length > 524288) {
                    source.Seek(-524288,SeekOrigin.End);
                    int b;
                    while ((b = source.ReadByte()) != -1 && b != 10) {}
                }
                using (var target = File.Create(output)) source.CopyTo(target);
            }
            string[] old = Directory.GetFiles(folder,"disconnect-????????-??????-???.jsonl");
            Array.Sort(old, StringComparer.Ordinal);
            for(int i=0; i<old.Length-5; i++) {
                if (System.Text.RegularExpressions.Regex.IsMatch(Path.GetFileName(old[i]),
                       @"^disconnect-[0-9]{8}-[0-9]{6}-[0-9]{3}\.jsonl$")) File.Delete(old[i]);
            }
        } catch (IOException) {} catch (UnauthorizedAccessException) {}
    }

    static void Main() {
        bool first;
        using (var guard = new Mutex(true, @"Local\VentunoQ-SSH-Reconnect", out first)) {
            if (!first) return;
            var info = new ProcessStartInfo {
                FileName = Path.Combine(Environment.SystemDirectory, @"OpenSSH\ssh.exe"),
                Arguments = "-T -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectionAttempts=1 "+
                    "-o ClearAllForwardings=yes -o ServerAliveInterval=3 -o ServerAliveCountMax=2 ventunoq "+
                    "\"exec tail -n 1 -F -s 0.05 --max-unchanged-stats=2 ~/.local/state/ventuno-fpv/drive.jsonl\"",
                UseShellExecute = false, CreateNoWindow = true, WindowStyle = ProcessWindowStyle.Hidden,
                RedirectStandardInput = true, RedirectStandardError = true, RedirectStandardOutput = true
            };
            Save("{\"event\":\"collector_start\"}");
            bool online=false;
            for (;;) {
                try {
                    using (var child = Process.Start(info)) {
                        child.StandardInput.Close();
                        child.BeginErrorReadLine();
                        string line;
                        while ((line=child.StandardOutput.ReadLine())!=null) {
                            if (line.Length>2048 || !line.StartsWith("{\"boot\":\"", StringComparison.Ordinal)
                                || !line.EndsWith("}", StringComparison.Ordinal)) continue;
                            if (!online) {Save("{\"event\":\"ssh_up\"}"); online=true;}
                            Save(line);
                        }
                        child.WaitForExit();
                    }
                } catch (System.ComponentModel.Win32Exception) {}
                  catch (IOException) {}
                if (online) { Save("{\"event\":\"ssh_lost\"}"); Snapshot(); }
                online=false;
                Thread.Sleep(4000);
            }
        }
    }
}
