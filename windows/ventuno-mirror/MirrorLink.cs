using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Forms;

// Keep separate from the optional full-vehicle installer and its telemetry agent.
sealed class MirrorLink {
    internal const string Session = "LC_ALL=C grdctl status --show-credentials 2>/dev/null && echo END_VQ && cat >/dev/null";
    internal const string Title = "벤투노 미러링";
    static readonly string Root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        @"IRCVLab\VentunoMirror\Pairing");
    static readonly string Saved = Path.Combine(Root, "current.txt");
    static readonly string Tools = Path.Combine(Environment.SystemDirectory, "OpenSSH");
    internal readonly string Address, Account;
    readonly string folder;
    readonly bool legacy;

    internal MirrorLink(string address, string account) {
        if (!Regex.IsMatch(address, @"\A[a-zA-Z0-9][a-zA-Z0-9.-]{0,200}\z") ||
            Uri.CheckHostName(address) == UriHostNameType.Unknown ||
            !Regex.IsMatch(account, @"\A[a-z_][a-z0-9_-]{0,31}\z"))
            throw new ArgumentException("보드 이름 또는 IPv4 주소와 계정을 확인하세요.");
        Address = address.ToLowerInvariant();
        Account = account;
        folder = Path.Combine(Root, "pc-" + Account + "@" + Address);
    }
    MirrorLink() { legacy = true; }
    internal static MirrorLink Load() {
        try {
            if (File.Exists(Saved)) {
                string[] fields = File.ReadAllLines(Saved);
                if (fields.Length == 2) return new MirrorLink(fields[0], fields[1]);
            }
            string config = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), @".ssh\config");
            if (File.Exists(config) && Regex.IsMatch(File.ReadAllText(config),
                    @"(?im)^[ \t]*Host[ \t]+ventunoq(?:\s|$)")) return new MirrorLink();
        } catch (Exception) { }
        return null;
    }
    internal static bool Available {
        get { return File.Exists(Path.Combine(Tools,"ssh.exe")) && File.Exists(Path.Combine(Tools,"ssh-keygen.exe")); }
    }
    ProcessStartInfo Command(string exe, string args) {
        var start = new ProcessStartInfo(Path.Combine(Tools,exe),args) {
            CreateNoWindow=true, UseShellExecute=false, RedirectStandardInput=true,
            RedirectStandardOutput=true, RedirectStandardError=true, StandardOutputEncoding=Encoding.UTF8
        };
        if (!legacy) start.WorkingDirectory=folder;
        return start;
    }
    const string PrivateProfile = "-F none -o UserKnownHostsFile=known_hosts -o HostKeyAlgorithms=ssh-ed25519 " +
        "-o IdentitiesOnly=yes -o IdentityAgent=none -o UpdateHostKeys=no ";
    string Target { get { return legacy ? "ventunoq" : Account+"@"+Address; } }
    internal ProcessStartInfo Tunnel(int port) {
        return Command("ssh.exe", (legacy ? "" : PrivateProfile+"-i id_ed25519 ") +
            "-T -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=6 " +
            "-o ServerAliveInterval=4 -o ServerAliveCountMax=2 -o ExitOnForwardFailure=yes " +
            "-L 127.0.0.1:"+port+":127.0.0.1:3389 "+Target+" \""+Session+"\"");
    }
    static string Run(ProcessStartInfo start, string input, int timeout, string failure) {
        using (var p=Process.Start(start)) {
            var output=p.StandardOutput.ReadToEndAsync();
            var error=p.StandardError.ReadToEndAsync();
            try {
                if (input!=null) {
                    byte[] bytes=Encoding.UTF8.GetBytes(input);
                    p.StandardInput.BaseStream.Write(bytes,0,bytes.Length);
                }
                p.StandardInput.Close();
                if (!p.WaitForExit(timeout)) throw new Exception("연결 시간이 지났습니다. 다시 시도하세요.");
                if (p.ExitCode!=0) {
                    string msg=error.Result;
                    if (msg.Contains("REMOTE HOST IDENTIFICATION HAS CHANGED"))
                        throw new Exception("보드의 SSH 지문이 바뀌어 연결을 중단했습니다. 보드에서 지문을 확인하세요.");
                    if (msg.Contains("Permission denied")) throw new Exception("로그인하지 못했습니다. 계정과 보드 비밀번호를 확인하세요.");
                    if (msg.Contains("Host key verification failed")) throw new Exception("보드 지문 확인을 취소했습니다.");
                    throw new Exception(failure);
                }
                return output.Result;
            } finally { if (!p.HasExited) p.Kill(); }
        }
    }
    internal void Pair() {
        Directory.CreateDirectory(folder);
        string key=Path.Combine(folder,"id_ed25519");
        if (!File.Exists(key)) {
            if (File.Exists(key+".pub")) throw new Exception("PC 키 파일이 일부만 남아 있습니다. 기존 파일을 유지했습니다.");
            Run(Command("ssh-keygen.exe","-q -t ed25519 -N \"\" -C ventuno-mirror -f id_ed25519"),
                null,15000,"PC 전용 키를 만들 수 없습니다.");
        }
        string pub=File.ReadAllText(key+".pub").Trim();
        if (!Regex.IsMatch(pub,@"\Assh-ed25519 [A-Za-z0-9+/=]+ ventuno-mirror\z"))
            throw new Exception("미러링 공개 키 형식이 올바르지 않습니다.");
        string entry="restrict,port-forwarding,permitopen=\"127.0.0.1:3389\",command=\""+Session+"\" "+pub;
        // Only the public key crosses the tunnel. Shell input is fixed except for validated base64.
        string script="set -eu\numask 077\ncommand -v grdctl >/dev/null || exit 41\n"+
            "mkdir -p ~/.ssh\ntouch ~/.ssh/authorized_keys\n"+
            "grep -Fqx -- '"+entry+"' ~/.ssh/authorized_keys || printf '\\n%s\\n' '"+entry+"' >> ~/.ssh/authorized_keys\n"+
            "echo VQ_PAIRED\n";
        var auth=Command("ssh.exe", PrivateProfile+"-T -o StrictHostKeyChecking=ask -o ConnectTimeout=8 "+
            "-o NumberOfPasswordPrompts=1 -o PreferredAuthentications=password "+Target+" sh -s");
        auth.EnvironmentVariables["SSH_ASKPASS"]=Application.ExecutablePath;
        auth.EnvironmentVariables["SSH_ASKPASS_REQUIRE"]="force";
        auth.EnvironmentVariables["DISPLAY"]="ventuno";
        auth.EnvironmentVariables["VENTUNO_PROMPT"]=Target;
        var result=Run(auth,script,180000,"같은 공유기인지, 보드 주소와 화면 공유 설치가 맞는지 확인하세요.");
        if (!result.Contains("VQ_PAIRED")) throw new Exception("이 PC의 등록을 확인하지 못했습니다.");
        // Confirm public-key authentication before replacing a previously working profile.
        var test=Command("ssh.exe",PrivateProfile+"-T -i id_ed25519 -o BatchMode=yes -o StrictHostKeyChecking=yes "+
            "-o ConnectTimeout=6 "+Target+" \"echo END_VQ\"");
        if (!Run(test,null,15000,"등록한 PC 키로 접속할 수 없습니다. 보드의 화면 공유 상태를 확인하세요.")
            .Contains("END_VQ")) throw new Exception("보드가 화면 공유 요청에 응답하지 않았습니다.");
        File.WriteAllLines(Saved,new[]{Address,Account},new UTF8Encoding(false));
    }

    // Windows OpenSSH starts this same GUI executable as its askpass helper.
    internal static int Prompt(string prompt, string target) {
        string answer;
        if (prompt.Contains("continue connecting")) {
            var hash=Regex.Match(prompt,@"SHA256:[A-Za-z0-9+/=]+");
            if (!hash.Success) return 1;
            var result=MessageBox.Show(target+"\n\n"+hash.Value+
                "\n\n보드에서 확인한 SSH 지문과 같으면 예를 누르세요.",Title+" · 처음 연결",
                MessageBoxButtons.YesNo, MessageBoxIcon.Question,MessageBoxDefaultButton.Button2);
            answer=result==DialogResult.Yes ? "yes" : "no";
        } else if (prompt.EndsWith("password:",StringComparison.OrdinalIgnoreCase)) {
            using (var f=Dialog("보드 로그인",158)) {
                var password=Box(f,"보드 비밀번호", "",46);
                password.UseSystemPasswordChar=true;
                f.Controls.Add(new Label{Text=target,AutoSize=true,Left=18,Top=15});
                Confirm(f,"로그인",100);
                if (f.ShowDialog()!=DialogResult.OK || password.Text.Length==0) return 1;
                answer=password.Text;
            }
        } else return 1;
        byte[] bytes=Encoding.UTF8.GetBytes(answer+"\n");
        using (var stream=Console.OpenStandardOutput()) stream.Write(bytes,0,bytes.Length);
        Array.Clear(bytes,0,bytes.Length);
        return 0;
    }
    static Form Dialog(string title, int height) {
        return new Form { Text=Title+" · "+title, StartPosition=FormStartPosition.CenterScreen,
            ClientSize=new Size(450,height), Font=new Font("Malgun Gothic",10),
            MaximizeBox=false,MinimizeBox=false,FormBorderStyle=FormBorderStyle.FixedDialog,
            AutoScaleMode=AutoScaleMode.Dpi,AutoScaleDimensions=new SizeF(96,96) };
    }
    static TextBox Box(Form f,string caption,string text,int y) {
        f.Controls.Add(new Label {Text=caption,AutoSize=true,Left=18,Top=y+4});
        var input=new TextBox {Text=text,Left=134,Top=y,Width=296};
        f.Controls.Add(input);
        return input;
    }
    static Button Confirm(Form f,string caption,int top) {
        var button=new Button {Text=caption,Left=320,Top=top,Width=110,Height=36,DialogResult=DialogResult.OK};
        f.Controls.Add(button); f.AcceptButton=button;
        return button;
    }
    internal static MirrorLink Configure(IWin32Window owner,MirrorLink current) {
        using (var f=Dialog("새 PC 연결",288)) {
            f.Controls.Add(new Label{Text="PC와 보드를 같은 공유기에 연결하세요.\n기본 설정이면 아래 값을 그대로 사용하세요.",
                AutoSize=true,Left=18,Top=15});
            var address=Box(f,"보드 주소",current==null ? "ventunoq.local" : current.Address??"ventunoq.local",78);
            var user=Box(f,"보드 계정",current==null ? "arduino" : current.Account??"arduino",119);
            var info=new Label{Text="처음 한 번 보드에 로그인하면 이 PC의 미러링 전용\n공개 키를 등록합니다. 비밀번호는 저장하지 않습니다.",
                Left=18,Top=165,Size=new Size(415,62)};
            f.Controls.Add(info);
            var pair=Confirm(f,"연결",232);
            pair.DialogResult=DialogResult.None;
            bool busy=false;
            MirrorLink link=null;
            f.FormClosing+=delegate(object sender,FormClosingEventArgs args){args.Cancel=busy;};
            pair.Click+=async delegate {
                if(busy)return;
                busy=true;
                pair.Enabled=address.Enabled=user.Enabled=false;
                info.Text="보드에 연결 중입니다. 지문과 비밀번호 창을 확인하세요.";
                try {
                    var next=new MirrorLink(address.Text.Trim(),user.Text.Trim());
                    await Task.Run((Action)next.Pair);
                    link=next;
                } catch(Exception ex) {
                    info.Text=ex.Message;
                } finally {
                    busy=false;
                    pair.Enabled=address.Enabled=user.Enabled=true;
                }
                if(link!=null) f.DialogResult=DialogResult.OK;
            };
            return f.ShowDialog(owner)==DialogResult.OK ? link : null;
        }
    }
}
