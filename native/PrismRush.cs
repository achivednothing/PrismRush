using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using Map = System.Collections.Generic.Dictionary<string,object>;

// One connection = one clip. Only validated TikTok identifiers, never URLs or commands.
internal static class PrismRush {
    const string Origin = "chrome-extension://memknhdihefpeohojahjhgdiamjfeedb/";
    const int MaxBytes = 200 * 1024 * 1024;
    const string Input = " -protocol_whitelist file -f mov -enable_drefs 0 -use_absolute_path 0 -i ";
    static readonly Stream In = Console.OpenStandardInput(), Out = Console.OpenStandardOutput();
    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    static volatile bool cancelled;
    static string folder, output, encoder, probe;
    static int scale, brightness, saturation;
    class Failure : Exception { public Failure(string message) : base(message) {} }
    static JavaScriptSerializer Json() { return new JavaScriptSerializer {MaxJsonLength=400000, RecursionLimit=12}; }
    static string Get(Map m,string name) { object v; return m.TryGetValue(name,out v) ? Convert.ToString(v, Inv) : ""; }
    static int Int(Map m, string name, int min, int max) {
        object o;
        if (!m.TryGetValue(name,out o) || !(o is int) || (int)o < min || (int)o > max) throw new Failure("Invalid export setting: " + name);
        return (int)o;
    }
    static byte[] ReadBytes(int n) {
        if (n < 1 || n > 300000) throw new Failure("Invalid message size.");
        byte[] b=new byte[n]; int pos=0;
        while(pos<n) { int got=In.Read(b,pos,n-pos); if(got==0) throw new EndOfStreamException(); pos+=got; }
        return b;
    }
    static Map Read() {
        string payload=new UTF8Encoding(false,true).GetString(ReadBytes(BitConverter.ToInt32(ReadBytes(4),0)));
        var m=Json().Deserialize<Map>(payload);
        string type=Get(m,"type");
        if(type=="download" && m.Count==3 && m.ContainsKey("id") && m["id"] is string && m.ContainsKey("handle") && m["handle"] is string) return m;
        if(type=="next" && m.Count==1) return m;
        if(type=="start" && m.Count==5 && m.ContainsKey("bytes") && m.ContainsKey("scale") && m.ContainsKey("brightness") && m.ContainsKey("saturation")) return m;
        if(type=="chunk" && m.Count==2 && m.ContainsKey("data") && m["data"] is string) return m;
        if((type=="end" || type=="ping" || type=="cancel") && m.Count==1) return m;
        throw new Failure("Unexpected message fields.");
    }
    // Join an unnamed, non-inheritable job before starting children. Children inherit
    // membership, not the handle. An abrupt browser shutdown cannot orphan FFmpeg.
    [StructLayout(LayoutKind.Sequential)] struct Limits {
        public long userTime,jobTime; public uint flags;
        public UIntPtr minSet,maxSet;public uint active;public UIntPtr affinity;
        public uint priority,scheduling;
    }
    [StructLayout(LayoutKind.Sequential)] struct Extended {
        public Limits basic; public ulong read,write,other,readBytes,writeBytes,otherBytes;
        public UIntPtr processMemory,jobMemory,peakProcess,peakJob;
    }
    [DllImport("kernel32.dll")] static extern IntPtr CreateJobObjectW(IntPtr attributes,IntPtr name);
    [DllImport("kernel32.dll")] static extern bool SetInformationJobObject(IntPtr job,int kind,ref Extended info,int length);
    [DllImport("kernel32.dll")] static extern bool AssignProcessToJobObject(IntPtr job,IntPtr process);
    [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();
    static void BindLifetime() {
        // The OS closes this sole raw job handle at host exit.
        IntPtr job=CreateJobObjectW(IntPtr.Zero,IntPtr.Zero);
        var limits=new Extended();limits.basic.flags=0x2000; // KILL_ON_JOB_CLOSE
        if(job==IntPtr.Zero || !SetInformationJobObject(job,9,ref limits,Marshal.SizeOf(limits)) || !AssignProcessToJobObject(job,GetCurrentProcess()))
            throw new Failure("Windows could not isolate the encoder. No export was started.");
    }
    static void Send(object message) {
        byte[] data=Encoding.UTF8.GetBytes(Json().Serialize(message));
        lock(Out) { Out.Write(BitConverter.GetBytes(data.Length),0,4); Out.Write(data,0,data.Length); Out.Flush(); }
    }
    static void CheckCancel() { if(cancelled) throw new Failure("Export cancelled."); }
    static void Receive(Map start) {
        int expected=Int(start,"bytes",16,MaxBytes);
        scale=Int(start,"scale",1,4);
        if(scale==3) throw new Failure("Unsupported scale.");
        brightness=Int(start,"brightness",100,500);
        saturation=Int(start,"saturation",50,300);
        BindLifetime();
        folder=Path.Combine(output,".prism-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(folder);
        using(var file=new FileStream(Path.Combine(folder,"in.mp4"),FileMode.CreateNew,FileAccess.Write,FileShare.None)) {
            Send(new {type="ready"});
            while(true) {
                Map msg=Read(); string type=Get(msg,"type");
                if(type=="cancel") throw new Failure("Export cancelled.");
                if(type=="end" && file.Length==expected) break;
                if(type!="chunk") throw new Failure("Incomplete video transfer.");
                byte[] part=Convert.FromBase64String(Get(msg,"data"));
                if(part.Length<1 || part.Length>196608 || file.Length+part.Length>expected) throw new Failure("Invalid video transfer.");
                file.Write(part,0,part.Length); Send(new {type="ack", received=file.Length});
            }
        }
        // No more messages are valid here except cancel; EOF also cancels.
        Thread watcher=new Thread(new ThreadStart(delegate { try { Read(); } catch {} cancelled=true; }));
        watcher.IsBackground=true; watcher.Start();
    }
    static string Run(string exe,string args,double duration) {
        CheckCancel();
        var info=new ProcessStartInfo(exe,args) {WorkingDirectory=folder, UseShellExecute=false, CreateNoWindow=true,
            RedirectStandardInput=true, RedirectStandardOutput=true, RedirectStandardError=true};
        var text=new StringBuilder(); int last=-1;
        using(var p=new Process {StartInfo=info}) {
            p.OutputDataReceived+=delegate(object sender,DataReceivedEventArgs e) {
                if(e.Data==null) return;
                if(duration==0) { if(text.Length<300000) text.AppendLine(e.Data); return; }
                long us;
                if(e.Data.StartsWith("out_time_us=") && long.TryParse(e.Data.Substring(12),out us)) {
                    int pct=(int)Math.Max(0,Math.Min(99,100.0*us/1000000.0/duration));
                    if(pct>last) { last=pct; try { Send(new {type="progress",percent=pct}); } catch { cancelled=true; } }
                }
            };
            p.ErrorDataReceived+=delegate {};
            p.Start();
            try {
                p.StandardInput.Close();p.BeginOutputReadLine();p.BeginErrorReadLine();
                var clock=Stopwatch.StartNew();
                while(!p.WaitForExit(120)) {
                    CheckCancel();
                    if(clock.Elapsed.TotalSeconds>(duration==0?30:7200)) throw new Failure("The encoder timed out. Try a smaller clip.");
                    if(duration!=0) {
                        var f=new FileInfo(Path.Combine(folder,"render.mp4"));
                        if(f.Exists && f.Length>4L*1024*1024*1024) throw new Failure("Output exceeds 4 GiB. Try a smaller scale.");
                    }
                }
                p.WaitForExit(); CheckCancel();
                if(p.ExitCode!=0) throw new Failure(duration==0 ? "Cannot read or package this MP4. Please try another clip." : "Encoding failed. Check free disk space and FFmpeg support for zscale and 10-bit x265.");
                return text.ToString();
            } finally { if(!p.HasExited) { try {p.Kill();p.WaitForExit(3000);}catch {} } }
        }
    }
    class Clip {
        public int w,h; public double seconds,videoLength,audioLength; public string range, matrix,transfer,primaries,codec,format; public bool audio;
    }
    static Clip Inspect(string filename) {
        string result=Run(probe,"-v error -show_entries stream=codec_type,width,height,pix_fmt,color_range,color_space,color_transfer,color_primaries,sample_aspect_ratio,codec_name,duration:stream_side_data=rotation:format=duration -of json"+Input+filename,0);
        var data=Json().Deserialize<Map>(result); Map video=null; Clip c=new Clip();
        foreach(Map s in (System.Collections.IEnumerable)data["streams"]) {
            if(Get(s,"codec_type")=="video" && video==null) {
                video=s;
                double.TryParse(Get(s,"duration"),NumberStyles.Float,Inv,out c.videoLength);
            }
            if(Get(s,"codec_type")=="audio" && !c.audio) {
                c.audio=true;
                double.TryParse(Get(s,"duration"),NumberStyles.Float,Inv,out c.audioLength);
            }
        }
        if(video==null) throw new Failure("No video track found.");
        c.w=Int(video,"width",32,4096); c.h=Int(video,"height",32,4096);
        if(video.ContainsKey("side_data_list")) foreach(Map sd in (System.Collections.IEnumerable)video["side_data_list"]) {
            int rot; if(int.TryParse(Get(sd,"rotation"),out rot) && Math.Abs(rot%180)==90) { int tmp=c.w; c.w=c.h; c.h=tmp; }
        }
        if(!double.TryParse(Get((Map)data["format"],"duration"),NumberStyles.Float,Inv,out c.seconds) || !(c.seconds>0 && c.seconds<=602)) throw new Failure("Choose an MP4 up to 10 minutes long.");
        string sar=Get(video,"sample_aspect_ratio");
        if(sar!="" && sar!="1:1" && sar!="0:1") throw new Failure("Choose a square-pixel MP4.");
        c.range=Get(video,"color_range")=="pc"?"full":"limited";c.matrix=Get(video,"color_space");
        c.transfer=Get(video,"color_transfer");c.primaries=Get(video,"color_primaries");c.codec=Get(video,"codec_name");c.format=Get(video,"pix_fmt");return c;
    }
    static void CheckOutput(long size,double sourceVideo,double encodedVideo,double sourceAudio,double encodedAudio) {
        if(size<=0 || size>4L*1024*1024*1024) throw new Failure("Output is empty or exceeds 4 GiB. Try a smaller scale.");
        if(!(encodedVideo>0) || (sourceVideo>0 && Math.Abs(encodedVideo-sourceVideo)>0.25) ||
           (sourceAudio>0 && (!(encodedAudio>0) || Math.Abs(encodedAudio-sourceAudio)>0.15)))
            throw new Failure("A track changed length during export. No file was saved.");
    }
    static bool Standard(string tag) {
        return tag=="" || tag=="unknown" || tag=="bt709" || tag=="bt470bg" || tag=="smpte170m";
    }
    static string Render() {
        Clip src=Inspect("in.mp4");
        if(src.seconds>600 || Math.Max(src.w,src.h)>3840 || Math.Min(src.w,src.h)>2160) throw new Failure("Choose an SDR MP4 up to 4K and 10 minutes.");
        if(!Standard(src.primaries) || !Standard(src.matrix) || (!Standard(src.transfer) && src.transfer!="iec61966-2-1"))
            throw new Failure("HDR, wide gamut or unsupported color tags. Start with a standard SDR MP4.");
        if(!src.format.StartsWith("yuv")) throw new Failure("Choose a standard YUV MP4.");
        double factor=Math.Min(scale,Math.Min(3840.0/Math.Max(src.w,src.h),2160.0/Math.Min(src.w,src.h)));
        int w=2*(int)Math.Floor(src.w*factor/2+0.5), h=2*(int)Math.Floor(src.h*factor/2+0.5);
        int nits=brightness*2;
        string matrix=src.matrix=="smpte170m"?"smpte170m":(src.matrix=="bt470bg"?"bt470bg":"709");
        string prim=src.primaries=="smpte170m"?"smpte170m":(src.primaries=="bt470bg"?"bt470bg":"709");
        string trc=src.transfer=="iec61966-2-1"?"iec61966-2-1":"709";
        // Linearize SDR, change primaries, resample, and encode PQ. White maps to 200–1000 cd/m².
        string vf="hue=s="+(saturation/100.0).ToString("0.00",Inv)+
            ",zscale=min="+matrix+":tin="+trc+":pin="+prim+":rin="+src.range+":p=709:t=linear:npl="+nits+",format=gbrpf32le"+
            ",zscale=p=2020:t=smpte2084:m=2020_ncl:r=limited:npl="+nits+":filter=lanczos:w="+w+":h="+h+":dither=ordered,format=yuv420p10le,setsar=1";
        const string x265="pools=6:frame-threads=2:log-level=error:hdr10=1:colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc:master-display=G(8500,39850)B(6550,2300)R(35400,14600)WP(15635,16450)L(10000000,1)";
        Run(encoder,"-hide_banner -v error -xerror -nostdin -n -progress pipe:1 -filter_threads 4 -threads 4"+Input+"in.mp4"+
            " -map 0:v:0 -map 0:a:0? -map_metadata -1 -map_chapters -1 -vf "+vf+" -c:v libx265 -preset veryfast -crf 18 -pix_fmt yuv420p10le -tag:v hvc1"+
            " -color_primaries bt2020 -color_trc smpte2084 -colorspace bt2020nc -color_range tv -x265-params "+x265+
            " -fps_mode passthrough -c:a aac -b:a 192k -t 600 -movflags +faststart+write_colr render.mp4",src.seconds);
        Clip dst=Inspect("render.mp4");
        if(dst.w!=w || dst.h!=h || dst.codec!="hevc" || dst.format!="yuv420p10le" || dst.transfer!="smpte2084" || dst.primaries!="bt2020" || dst.matrix!="bt2020nc" || dst.audio!=src.audio || Math.Abs(dst.seconds-src.seconds)>0.5) throw new Failure("Output failed verification. No file was saved.");
        string filename="PrismRush-"+DateTime.Now.ToString("yyyyMMdd-HHmmss",Inv)+"-"+Guid.NewGuid().ToString("N").Substring(0,6)+"-HDR10.mp4";
        string dest=Path.Combine(output,filename), staged=Path.Combine(folder,"render.mp4");
        CheckOutput(new FileInfo(staged).Length,src.videoLength,dst.videoLength,src.audioLength,dst.audioLength);
        CheckCancel(); File.Move(staged,dest); return dest;
    }
    // Match yt-dlp's single playback ID and its codec/resolution/bitrate variants.
    // Use the same allowlist for selection and validation, never the download rendition.
    const string PlaybackId = @"(?:play|(?:h264|bytevc1)_[0-9]+p_[0-9]+(?:-[0-9]+)?)";
    const string PlaybackSelector = "best[format_id~='^"+PlaybackId+"$'][ext=mp4][protocol=https]"+
        "[vcodec!=none][acodec!=none][format_note!~=?'(?i)watermark'][filesize<=?209715200]";
    static bool IsPlayback(string id,string marker) {
        if(String.IsNullOrEmpty(marker) || marker.IndexOf("watermark",StringComparison.OrdinalIgnoreCase)>=0) return false;
        string[] fields=marker.Split('|');
        return fields.Length==3 && fields[0]==id && Regex.IsMatch(fields[1],@"\A"+PlaybackId+@"\z");
    }
    static void Download(Map cfg,Map request) {
        string id=Get(request,"id"),handle=Get(request,"handle");
        if(!Regex.IsMatch(id,@"\A[0-9]{10,22}\z") || !Regex.IsMatch(handle,@"\A@[A-Za-z0-9_.-]{1,40}\z"))
            throw new Failure("Invalid TikTok handle or video ID.");
        // Existing installations can use the trusted tool next to their pinned ffmpeg.exe.
        string tool=Get(cfg,"ytdlp");
        if(tool=="") tool=Path.Combine(Path.GetDirectoryName(encoder),"yt-dlp.exe");
        if(!Regex.IsMatch(tool,@"\A[A-Za-z]:[\\/]") || !File.Exists(tool) || !String.Equals(Path.GetFileName(tool),"yt-dlp.exe",StringComparison.OrdinalIgnoreCase))
            throw new Failure("yt-dlp.exe was not found. Check the PrismRush Windows helper setup.");
        BindLifetime();
        folder=Path.Combine(output,".prism-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(folder);
        string path=Path.Combine(folder,"in.mp4");
        // Only a combined HTTPS playback MP4. Never choose TikTok's stamped 'download' rendition.
        string args="--ignore-config --no-plugin-dirs --no-js-runtimes --no-remote-components --no-cache-dir --no-playlist --use-extractors TikTok "+
            "--socket-timeout 15 --retries 1 --extractor-retries 1 --no-overwrites --no-part --no-mtime --fixup never --max-filesize 209715200 "+
            "--match-filters \"duration<=600 & !is_live\" --no-progress --no-simulate --print \"before_dl:%(id)s|%(format_id)s|%(format_note)s\" "+
            "--format-sort-force -S res -f \""+PlaybackSelector+"\" -o in.mp4 -- https://www.tiktok.com/"+handle+"/video/"+id;
        var info=new ProcessStartInfo(tool,args){WorkingDirectory=folder,UseShellExecute=false,CreateNoWindow=true,
            RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true};
        Send(new {type="fetching"});
        // While the downloader runs, the only valid early message is cancellation.
        // The outstanding read becomes the first pull after we announce the file.
        var first=Task.Factory.StartNew<Map>(Read);
        string marker=null; bool unavailable=false;
        using(var p=new Process {StartInfo=info}) {
            p.OutputDataReceived+=delegate(object sender,DataReceivedEventArgs e){if(!String.IsNullOrEmpty(e.Data)) marker=e.Data;};
            p.ErrorDataReceived+=delegate(object sender,DataReceivedEventArgs e){if(e.Data!=null && e.Data.Contains("Requested format is not available")) unavailable=true;};
            p.Start();
            try {
                p.StandardInput.Close();p.BeginOutputReadLine();p.BeginErrorReadLine();
                var elapsed=Stopwatch.StartNew();
                while(!p.WaitForExit(120)) {
                    if(first.IsCompleted) throw new Failure("Download cancelled.");
                    if(elapsed.Elapsed.TotalSeconds>180) throw new Failure("The yt-dlp download timed out. Try again later.");
                    var partial=new FileInfo(path);
                    if(partial.Exists && partial.Length>MaxBytes) throw new Failure("The playback MP4 exceeds 200 MiB.");
                }
                p.WaitForExit();
                if(unavailable) throw new Failure("No compatible playback MP4 with sound was found. Watermarked downloads are disabled.");
                if(p.ExitCode!=0) throw new Failure("yt-dlp couldn’t retrieve this public video. Check the link or update yt-dlp.");
            } finally { if(!p.HasExited) {try{p.Kill();p.WaitForExit(3000);}catch{}} }
        }
        if(first.IsCompleted) throw new Failure("Download cancelled.");
        if(!IsPlayback(id,marker)) throw new Failure("Could not verify the playback format or post ID. Nothing was saved.");
        var file=new FileInfo(path);
        if(!file.Exists || file.Length<16 || file.Length>MaxBytes) throw new Failure("No complete MP4 within the 200 MiB limit.");
        // Some play files have an extra nonstandard audio track outside mdat.
        // Repackage without transcoding, and keep the first video and main audio.
        File.Move(path,Path.Combine(folder,"play.mp4"));
        Run(encoder,"-hide_banner -v error -xerror -nostdin -n"+Input+"play.mp4 -map 0:V:0 -map 0:a:0 -c copy -map_metadata -1 -map_chapters -1 -movflags +faststart in.mp4",0);
        if(first.IsCompleted) throw new Failure("Download cancelled.");
        file.Refresh();
        if(!file.Exists || file.Length<16 || file.Length>MaxBytes) throw new Failure("No complete MP4 within the 200 MiB limit.");
        Clip clip=Inspect("in.mp4");
        if(clip.seconds>600 || !clip.audio) throw new Failure("Expected an MP4 with sound, up to 10 minutes long.");
        using(var stream=file.OpenRead()) {
            // The extension protocol uses 'play' as a category, not the extractor's raw format ID.
            Send(new {type="file",id=id,format="play",bytes=stream.Length});
            byte[] data=new byte[196608];
            while(stream.Position<stream.Length) {
                long offset=stream.Position;
                Map msg=offset==0 ? first.Result : Read();
                if(Get(msg,"type")!="next") throw new Failure("Download cancelled.");
                int n=stream.Read(data,0,data.Length);
                if(n==0) throw new Failure("Incomplete video file.");
                Send(new {type="data",offset=offset,data=Convert.ToBase64String(data,0,n)});
            }
        }
        Send(new {type="complete"});
    }
    static string Tool(Map config,string key) {
        string path=Get(config,key);
        if(!Path.IsPathRooted(path) || !File.Exists(path) || !String.Equals(Path.GetFileName(path),key+".exe",StringComparison.OrdinalIgnoreCase)) throw new Failure("Run encoder setup again to locate FFmpeg and FFprobe.");
        return path;
    }
    static void Main(string[] args) {
        if(args.Length<1 || args[0]!=Origin) return;
        try {
            var cfg=Json().Deserialize<Map>(File.ReadAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"tools.json")));
            encoder=Tool(cfg,"ffmpeg"); probe=Tool(cfg,"ffprobe"); output=Get(cfg,"output");
            if(!Path.IsPathRooted(output)) throw new Failure("Run encoder setup to select an output folder.");
            Map start=Read();
            if(Get(start,"type")=="download") {Download(cfg,start);return;}
            if(Get(start,"type")=="ping") {Send(new {type="pong",output=output});return;}
            if(Get(start,"type")!="start") throw new Failure("Expected an export request.");
            Receive(start); string dest=Render(); Send(new {type="done",path=dest});
        } catch(Exception e) {
            try { Send(new {type="error",message=e is Failure?e.Message:"Cannot finish the export. Check the MP4, encoder setup and disk space."}); } catch {}
        } finally {
            if(folder!=null) try {
                File.Delete(Path.Combine(folder,"play.mp4"));File.Delete(Path.Combine(folder,"in.mp4")); File.Delete(Path.Combine(folder,"render.mp4")); Directory.Delete(folder);
            } catch {}
        }
    }
}
