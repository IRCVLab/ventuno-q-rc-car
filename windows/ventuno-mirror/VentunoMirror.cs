using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Runtime.InteropServices;

[assembly: System.Reflection.AssemblyTitle("벤투노 미러링")]
[assembly: System.Reflection.AssemblyProduct("벤투노 미러링")]
[assembly: System.Reflection.AssemblyDescription("VENTUNO Q 원격 화면 · Windows x64")]
[assembly: System.Reflection.AssemblyVersion("1.1.0.0")]
[assembly: System.Reflection.AssemblyFileVersion("1.1.0.0")]

sealed class ScreenControl : AxHost {
    public ScreenControl() : base("1DF7C823-B2D4-4B54-975A-F2AC5D7CF8B8") {}
    public object Rdp { get {return GetOcx();} }
}

sealed class MirrorWindow : Form {
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int cmd);
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
    const string NameText="벤투노 미러링";
    readonly Label hint = new Label { Dock=DockStyle.Fill, TextAlign=ContentAlignment.MiddleCenter, ForeColor=Color.Gainsboro, Font=new Font("Malgun Gothic",13) };
    readonly Timer timer = new Timer { Interval=1000 };
    ScreenControl host;
    Process tunnel;
    bool busy, closing, live;
    int seconds, retry, failures;
    double aspect=16.0/9;
    string stage;

    MirrorLink link;
    readonly Button settings=new Button{ Text="연결 설정",Dock=DockStyle.Bottom,Height=42,Visible=false,
        Font=new Font("Malgun Gothic",10),BackColor=SystemColors.Control };
    void Configure() {
        if(busy || live || closing) return;
        timer.Stop(); Release(); settings.Visible=false; busy=true;
        try {
            MirrorLink choice=MirrorLink.Configure(this,link);
            if(choice!=null)link=choice;
        } finally {busy=false;}
        if(link==null){Close();return;}
        timer.Start();Open();
    }
    static string Field(string data, string field) {
        Match match=Regex.Match(data,@"(?m)^\s*"+field+@":[ \t]*([^\r\n]+)");
        if(!match.Success || match.Groups[1].Value=="(null)" || match.Groups[1].Value=="(hidden)") throw new InvalidOperationException();
        return match.Groups[1].Value;
    }
    public MirrorWindow() {
        BackColor=Color.Black;
        StartPosition=FormStartPosition.CenterScreen;
        var area=Screen.PrimaryScreen.WorkingArea;
        int w=(int)Math.Min(1280,Math.Min(area.Width*.80,area.Height*.76*aspect));
        ClientSize=new Size(w,(int)Math.Round(w/aspect));
        MinimumSize=new Size(365,230);
        Icon=Icon.ExtractAssociatedIcon(Path.Combine(Environment.SystemDirectory,"mstsc.exe"));
        Controls.Add(hint);Controls.Add(settings);
        settings.Click+=delegate {Configure();};
        Resize+=delegate { Fit(); };
        Shown+=delegate {
            if(!MirrorLink.Available) {
                MessageBox.Show(this,"Windows 선택적 기능에서 OpenSSH 클라이언트를 설치하세요.",NameText);
                Close();return;
            }
            link=MirrorLink.Load();
            if(link==null || (ModifierKeys & Keys.Control)!=0) Configure();
            else {timer.Start();Open();}
        };
        timer.Tick+=delegate {Tick();};
        FormClosing+=delegate {closing=true;timer.Stop();Release();};
    }
    void Fit() {
        if(host==null||WindowState==FormWindowState.Minimized)return;
        int w=ClientSize.Width, h=ClientSize.Height;
        int x=Math.Min(w,(int)Math.Round(h*aspect)), y=Math.Min(h,(int)Math.Round(w/aspect));
        host.SetBounds((w-x)/2,(h-y)/2,x,y);
    }
    void Status(string s) { Text=NameText+"  ·  "+s;hint.Text=s; }
    void Release() {
        live=false;
        var old=host; host=null;
        if(old!=null) {
            try { dynamic c=old.Rdp; if(c.Connected!=0)c.Disconnect(); } catch {}
            Controls.Remove(old);old.Dispose();
        }
        var p=tunnel;tunnel=null;
        if(p!=null) {
            try { p.StandardInput.Close();if(!p.HasExited)p.Kill(); } catch {}
            p.Dispose();
        }
    }
    void Later(string s) {
        if(closing)return;
        Release();hint.Visible=true;settings.Visible=true;
        retry=Math.Min(15,3+failures++*2);
        Status(s+"  ·  자동 재연결 대기 중");
    }
    async void Open() {
        if(busy||closing)return;
        busy=true;
        seconds=0;
        try {
            settings.Visible=false;
            Status("벤투노에 연결 중…");stage="SSH";
            var tmp=new TcpListener(IPAddress.Loopback,0);
            tmp.Start(); int port=((IPEndPoint)tmp.LocalEndpoint).Port; tmp.Stop();
            // A failed bind aborts SSH before the remote command runs. Keep stdin open for the window lifetime.
            Process p=tunnel=Process.Start(link.Tunnel(port));
            p.BeginErrorReadLine();
            Task<string> read=Task.Run(delegate {
                string line; var buffer=new StringBuilder();
                while((line=p.StandardOutput.ReadLine())!=null) {
                    if(line=="END_VQ")return buffer.ToString();
                    buffer.AppendLine(line);
                }
                throw new IOException();
            });
            if(await Task.WhenAny(read,Task.Delay(14000))!=read)throw new TimeoutException();
            string data=await read;
            if(closing||tunnel!=p)return;
            if(p.HasExited)throw new IOException();
            stage="화면 공유";
            string user=Field(data,"Username"),pass=Field(data,"Password");
            data=null;
            stage="RDP";
            host=new ScreenControl();Fit();Controls.Add(host);host.CreateControl();
            host.BringToFront();
            dynamic c=host.Rdp;
            c.Server="127.0.0.1";c.UserName=user;
            c.DesktopWidth=1920;c.DesktopHeight=1080;c.ColorDepth=32;
            stage="옵션";
            dynamic a=c.AdvancedSettings9;
            a.RDPPort=port;
            a.SmartSizing=true;
            a.EnableCredSspSupport=true;
            a.NegotiateSecurityLayer=true;
            // Local forwarding only. The dedicated SSH alias authenticates the board with a pinned host key.
            a.AuthenticationLevel=0;
            a.EnableAutoReconnect=false;
            a.RedirectClipboard=false;a.RedirectDrives=false;a.RedirectPrinters=false;
            a.RedirectSmartCards=false;a.RedirectPorts=false;
            try {c.SecuredSettings2.AudioRedirectionMode=2;} catch {}
            stage="로그인";
            a.ClearTextPassword=pass;pass=null;
            if(p.HasExited)throw new IOException();
            c.Connect();
            Status("화면 수신 중…");
        } catch(Exception e) {
            if(stage=="SSH") Later("보드 전원과 SSH 설정을 확인하세요");
            else if(stage=="화면 공유") Later("보드의 화면 공유와 키링을 확인하세요");
            else Later(stage+" 연결 오류 "+e.HResult.ToString("X"));
        } finally {busy=false;}
    }
    void Tick() {
        if(closing||busy)return;
        if(host==null) { if(--retry<=0)Open();return; }
        try {
            if(tunnel==null||tunnel.HasExited) {Later("연결 끊김");return;}
            dynamic c=host.Rdp;
            int state=c.Connected;
            if(state==1) {
                if(!live) {live=true;hint.Visible=false;failures=0;Text=NameText+"  ·  VENTUNO Q"; }
                int w=c.DesktopWidth,h=c.DesktopHeight;
                if(w>0&&h>0&&aspect!=(double)w/h) {aspect=(double)w/h;Fit();}
            } else if(live || ++seconds>20 || (state==0 && seconds>2)) {
                Later("화면 연결 끊김 "+c.ExtendedDisconnectReason);
            }
        } catch(Exception e) {Later("연결 "+e.GetType().Name);}
    }
    [STAThread] static void Main(string[] args) {
        SetProcessDPIAware();Application.EnableVisualStyles();
        string target=Environment.GetEnvironmentVariable("VENTUNO_PROMPT");
        if(!String.IsNullOrEmpty(target) && args.Length>0) {
            Environment.ExitCode=MirrorLink.Prompt(String.Join(" ",args).Trim(),target);
            return;
        }
        bool first;
        using(var m=new System.Threading.Mutex(true,@"Local\IRCVLab.VentunoMirror",out first)) {
            if(!first) {
                var me=Process.GetCurrentProcess();
                foreach(var p in Process.GetProcessesByName(me.ProcessName))
                    if(p.Id!=me.Id&&p.MainWindowHandle!=IntPtr.Zero) {
                        if(IsIconic(p.MainWindowHandle))ShowWindow(p.MainWindowHandle,9);
                        SetForegroundWindow(p.MainWindowHandle);break;
                    }
                return;
            }
            Application.Run(new MirrorWindow());
        }
    }
}
