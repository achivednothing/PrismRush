using System;
using System.IO;
using System.Text;
using System.Web.Script.Serialization;
using Microsoft.Win32;

// Explicit per-user registration only. No background service, browser automation, or downloads.
class Setup {
    const string Name="local.prismrush.encoder";
    const string Origin="chrome-extension://memknhdihefpeohojahjhgdiamjfeedb/";
    const string Key=@"Software\Chromium\NativeMessagingHosts\"+Name;
    static readonly string Root=AppDomain.CurrentDomain.BaseDirectory;
    static readonly string Manifest=Path.Combine(Root,"host.json"), Config=Path.Combine(Root,"tools.json");
    static readonly JavaScriptSerializer Json=new JavaScriptSerializer();
    static string Locate(string file) {
        foreach(string dir in Environment.GetEnvironmentVariable("PATH").Split(';')) {
            string path=dir.Trim().Trim('"');
            if(path.Length<3 || path[1]!=':' || path[2]!='\\' && path[2]!='/') continue;
            string tool=Path.GetFullPath(Path.Combine(path,file));
            if(File.Exists(tool)) return tool;
        }
        throw new Exception(file+" not found on PATH. Install the trusted yt-dlp, FFmpeg and FFprobe executables first.");
    }
    static string ReadRegistration() {
        using(RegistryKey k=Registry.CurrentUser.OpenSubKey(Key)) return k==null ? null : Convert.ToString(k.GetValue(""));
    }
    static void WriteNew(string path,string text) {
        using(var file=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None))
        using(var writer=new StreamWriter(file,new UTF8Encoding(false))) writer.Write(text);
    }
    static int Run(string mode) {
        if(mode!="--check" && mode!="--install" && mode!="--remove") {
            Console.WriteLine("Use --check (read only), --install or --remove.");return 2;
        }
        string existing=ReadRegistration();
        bool mine=String.Equals(existing,Manifest,StringComparison.OrdinalIgnoreCase);
        if(mode=="--remove") {
            if(!mine) throw new Exception("There is no registration for this folder. Nothing changed.");
            using (RegistryKey k=Registry.CurrentUser.OpenSubKey(Key)) {
                if(k==null || k.ValueCount!=1 || k.SubKeyCount!=0 || !String.Equals(Convert.ToString(k.GetValue("")),Manifest,StringComparison.OrdinalIgnoreCase)) throw new Exception("Registration changed. Nothing removed.");
            }
            Registry.CurrentUser.DeleteSubKey(Key);
            if(ReadRegistration()!=null) throw new Exception("Registration could not be removed.");
            File.Delete(Manifest);File.Delete(Config);
            Console.WriteLine("PrismRush encoder unregistered. Your exports were left intact.");return 0;
        }
        string exe=Path.Combine(Root,"PrismRush.exe");
        if(!File.Exists(exe)) throw new Exception("Missing PrismRush.exe.");
        var host=new {name=Name,description="PrismRush local HDR10 encoder",path=exe,type="stdio",allowed_origins=new[]{Origin}};
        string videos=Environment.GetFolderPath(Environment.SpecialFolder.MyVideos, Environment.SpecialFolderOption.DoNotVerify);
        if(!Path.IsPathRooted(videos)) throw new Exception("Windows Videos folder is unavailable.");
        var tools=new {ffmpeg=Locate("ffmpeg.exe"),ffprobe=Locate("ffprobe.exe"),ytdlp=Locate("yt-dlp.exe"),output=Path.Combine(videos,"PrismRush")};
        if(mode=="--check") { Console.WriteLine(Json.Serialize(new {host,tools,key=Key,registered=mine,conflict=existing!=null&&!mine}));return 0; }
        if(existing!=null || File.Exists(Config) || File.Exists(Manifest)) throw new Exception("Encoder or setup files already exist. Nothing overwritten.");
        bool configMade=false,hostMade=false;
        try {
            WriteNew(Config,Json.Serialize(tools));configMade=true;
            WriteNew(Manifest,Json.Serialize(host));hostMade=true;
            using(RegistryKey k=Registry.CurrentUser.CreateSubKey(Key)) {
                if(k.GetValue("")!=null) throw new Exception("A different encoder is already registered.");
                k.SetValue("",Manifest,RegistryValueKind.String);
            }
            if(!String.Equals(ReadRegistration(),Manifest,StringComparison.OrdinalIgnoreCase)) throw new Exception("Could not verify registration.");
        } catch {
            if(ReadRegistration()!=Manifest) {if(hostMade)File.Delete(Manifest);if(configMade)File.Delete(Config);} throw;
        }
        Console.WriteLine("Registered PrismRush for this Windows user. HDR files will go to "+tools.output);return 0;
    }
    static int Main(string[] args) {
        Console.OutputEncoding=new UTF8Encoding(false);
        try {return Run(args.Length==1?args[0]:"--check");} catch(Exception e) {Console.Error.WriteLine(e.Message);return 1;}
    }
}
