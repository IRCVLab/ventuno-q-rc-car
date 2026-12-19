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

    static bool Save(string record) {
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
            return true;
        } catch (IOException) {writer=null;}
          catch (UnauthorizedAccessException) {writer=null;}
        return false;
    }

    // Preserve the tail separately so idle heartbeats cannot overwrite a disconnect.
    static void Snapshot() {
        try {
            if (writer == null) return;
            writer.Flush();
            string output = Path.Combine(folder, "disconnect-" + DateTime.UtcNow.ToString("yyyyMMdd-HHmmss-fff") + ".jsonl");
            using (var target=File.Create(output)) {
                long head=Math.Max(0,2097152-new FileInfo(path).Length);
                foreach(string name in new[]{path+".1",path}) {
                    if (!File.Exists(name)) continue;
                    long limit=name==path ? 2097152 : head;
                    if (limit==0) continue;
                    using(var source=new FileStream(name,FileMode.Open,FileAccess.Read,FileShare.ReadWrite)) {
                        if(source.Length>limit) {
                            source.Seek(-limit-1,SeekOrigin.End);
                            int b;
                            while ((b=source.ReadByte())!=-1 && b!=10) {}
                        }
                        source.CopyTo(target);
                    }
                }
                target.Flush(true);
            }
            string[] old = Directory.GetFiles(folder,"disconnect-????????-??????-???.jsonl");
            Array.Sort(old, StringComparer.Ordinal);
            for(int i=0; i<old.Length-10; i++) {
                if (System.Text.RegularExpressions.Regex.IsMatch(Path.GetFileName(old[i]),
                       @"^disconnect-[0-9]{8}-[0-9]{6}-[0-9]{3}\.jsonl$")) File.Delete(old[i]);
            }
        } catch (IOException) {} catch (UnauthorizedAccessException) {}
    }

    static string last = "new";
    static readonly System.Text.RegularExpressions.Regex row = new System.Text.RegularExpressions.Regex(
        "^\\{\"boot\":\"([0-9a-f-]{36})\",\"seq\":([0-9]{1,20}),\"mono_ns\":([0-9]{1,20}),");
    static string Position(string line) {
        var m = row.Match(line);
        return m.Success ? m.Groups[1].Value+":"+m.Groups[2].Value+":"+m.Groups[3].Value : null;
    }

    static void RestorePosition() {
        if (!File.Exists(path)) return;
        try {
            using(var f=new FileStream(path, FileMode.Open,FileAccess.Read,FileShare.ReadWrite)) {
                f.Seek(Math.Max(0,f.Length-65536),SeekOrigin.Begin);
                using (var r=new StreamReader(f)) {
                    string line;
                    while ((line=r.ReadLine())!=null) {
                        int start=line.IndexOf("\"data\":",StringComparison.Ordinal);
                        if(start<0 || !line.EndsWith("}}",StringComparison.Ordinal)) continue;
                        string key=Position(line.Substring(start+7));
                        if (key!=null) last=key;
                    }
                }
            }
        } catch(IOException) {} catch(UnauthorizedAccessException) {}
    }

    // One diagnostic check on transport loss. Never send a control packet.
    static int RoundTrip(System.Net.IPAddress address) {
        if (address == null) return -2;
        try {
            using (var p=new System.Net.NetworkInformation.Ping()) {
                var reply=p.Send(address,450);
                if (reply!=null && reply.Status==System.Net.NetworkInformation.IPStatus.Success)
                    return (int)reply.RoundtripTime;
            }
        } catch(Exception) {}
        return -1;
    }

    static System.Net.IPAddress Gateway(System.Net.IPAddress peer) {
        if (peer==null) return null;
        try {
            var dst=peer.GetAddressBytes();
            foreach(var nic in System.Net.NetworkInformation.NetworkInterface.GetAllNetworkInterfaces()) {
                if(nic.OperationalStatus!=System.Net.NetworkInformation.OperationalStatus.Up) continue;
                var props=nic.GetIPProperties();
                foreach(var a in props.UnicastAddresses) {
                    if(a.Address.AddressFamily!=System.Net.Sockets.AddressFamily.InterNetwork) continue;
                    var ip=a.Address.GetAddressBytes();
                    var mask=a.IPv4Mask.GetAddressBytes();
                    bool match=true;
                    for(int i=0;i<4;i++) if((ip[i]&mask[i])!=(dst[i]&mask[i])) match=false;
                    if(!match) continue;
                    foreach(var gateway in props.GatewayAddresses)
                        if(gateway.Address.AddressFamily==a.Address.AddressFamily) return gateway.Address;
                }
            }
        } catch(Exception) {}
        return null;
    }

    static void Main() {
        bool first;
        using (var guard = new Mutex(true, @"Local\VentunoQ-SSH-Reconnect", out first)) {
            if (!first) return;
            RestorePosition();
            Save("{\"event\":\"collector_start\"}");
            for (;;) {
                bool online=false;
                int exitCode=-1;
                string observed=null;
                System.Net.IPAddress peer=null;
                var info = new ProcessStartInfo {
                    FileName = Path.Combine(Environment.SystemDirectory, @"OpenSSH\ssh.exe"),
                    Arguments = "-T -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectionAttempts=1 "+
                        "-o ClearAllForwardings=yes -o ServerAliveInterval=2 -o ServerAliveCountMax=2 ventunoq "+
                        "\"cd ~/ventuno-q-rc-car/data/fpv-boot && grep -q '^def stream(' drive_trace.py && exec /usr/bin/python3 -IB drive_trace.py --stream "+last+"\"",
                    UseShellExecute = false, CreateNoWindow = true, WindowStyle = ProcessWindowStyle.Hidden,
                    RedirectStandardInput = true, RedirectStandardError = true, RedirectStandardOutput = true
                };
                try {
                    using (var child = Process.Start(info)) {
                        child.StandardInput.Close();
                        child.BeginErrorReadLine();
                        string line;
                        while ((line=child.StandardOutput.ReadLine())!=null) {
                            if (line.Length>2048) continue;
                            if (line.StartsWith("peer ",StringComparison.Ordinal)) {
                                System.Net.IPAddress candidate;
                                if (System.Net.IPAddress.TryParse(line.Substring(5),out candidate) &&
                                    candidate.AddressFamily==System.Net.Sockets.AddressFamily.InterNetwork) {
                                    var b=candidate.GetAddressBytes();
                                    if (b[0]==10 || (b[0]==192 && b[1]==168) || (b[0]==172 && b[1]>=16 && b[1]<=31))
                                        peer=candidate;
                                }
                                continue;
                            }
                            if (System.Text.RegularExpressions.Regex.IsMatch(line,"^current [0-9a-f-]{36}$")) {
                                observed=line.Substring(8);
                                string changed=last=="new" ? "null" : (last.Split(':')[0]!=observed ? "true" : "false");
                                Save("{\"event\":\"ssh_up\",\"current_boot\":\""+observed+
                                     "\",\"boot_changed\":"+changed+",\"after\":\""+last+"\"}");
                                online=true;
                                continue;
                            }
                            if (!online) continue;
                            if (line=="{\"event\":\"first_sync\"}" || line=="{\"event\":\"cursor_missing\"}" ||
                                line=="{\"event\":\"backfill_start\"}" || line=="{\"event\":\"backfill_end\"}") {
                                Save(line); continue;
                            }
                            string key=Position(line);
                            if (key==null || !line.EndsWith("}",StringComparison.Ordinal)) continue;
                            if (Save(line)) last=key;
                        }
                        child.WaitForExit();
                        exitCode=child.ExitCode;
                    }
                } catch (System.ComponentModel.Win32Exception) {}
                  catch (IOException) {}
                if (online) {
                    Save("{\"event\":\"ssh_lost\",\"exit\":"+exitCode+",\"last\":\""+last+"\"}");
                    int board=RoundTrip(peer);
                    int gateway=RoundTrip(Gateway(peer));
                    Save("{\"event\":\"loss_probe\",\"board_ms\":"+board+",\"gateway_ms\":"+gateway+"}");
                    Snapshot();
                }
                Thread.Sleep(2500);
            }
        }
    }
}
