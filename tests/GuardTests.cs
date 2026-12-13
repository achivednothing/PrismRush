using System;
using System.Reflection;
class Guards {
    static int Main(string[] args) {
        if(args.Length==1 && args[0]=="--selector") {
            var selector=typeof(PrismRush).GetField("PlaybackSelector",BindingFlags.NonPublic|BindingFlags.Static);
            if(selector==null || !selector.IsLiteral) return 1;
            Console.WriteLine((string)selector.GetRawConstantValue());return 0;
        }
        var method=typeof(PrismRush).GetMethod("CheckOutput", BindingFlags.NonPublic|BindingFlags.Static);
        if(method==null) { Console.Error.WriteLine("Missing final byte and track-duration check");return 1; }
        long max=4L*1024*1024*1024;
        Action<long,double,double,double,double,bool> check=(bytes,v1,v2,a1,a2,ok)=>{
            bool accept=true;
            try{method.Invoke(null,new object[]{bytes,v1,v2,a1,a2});}
            catch(TargetInvocationException ex){ if(ex.InnerException.GetType().Name!="Failure")throw;accept=false; }
            if(accept!=ok)throw new Exception("Unexpected result: "+bytes+" "+v2+" "+a2);
        };
        check(max,60,60,60,60,true);check(max+1,60,60,60,60,false);check(0,60,60,60,60,false);
        check(100000,60,60,60,1,false);check(100000,60,1,60,60,false);check(100000,60,60,0,0,true);
        check(100000,60,60.02,1,1.02,true);Console.WriteLine("Final file and independent track guard tests passed");
        return CheckPlayback();
    }

    static int CheckPlayback() {
        var method=typeof(PrismRush).GetMethod("IsPlayback", BindingFlags.NonPublic|BindingFlags.Static,
            null, new Type[]{typeof(string),typeof(string)}, null);
        if(method==null || !method.IsPrivate || method.ReturnType!=typeof(bool)) {
            Console.Error.WriteLine("Missing private static bool IsPlayback(string id, string marker)");return 1;
        }
        const string id="1234567890123456789";
        Action<string,bool> check=(marker,expected)=>{
            bool actual=(bool)method.Invoke(null,new object[]{id,marker});
            if(actual!=expected)throw new Exception("Expected IsPlayback="+expected+" for '"+(marker??"<null>")+"'");
        };
        check(id+"|play|NA",true);
        check(id+"|h264_720p_3643265-0|NA",true);
        check(id+"|bytevc1_1080p_6362231-1|HD video",true);
        check(id+"|h264_540p_123|NA",true);
        foreach(string format in new[]{"download","audio","playback","replay","h264_720p_3643265-0x",
            "bytevc1_1080p_bad","xh264_540p_123"})check(id+"|"+format+"|NA",false);
        check("1234567890123456780|play|NA",false);
        check(id+"|play|watermark",false);
        check(id+"|h264_720p_3643265-0|HD with WaTeRmArK included",false);
        check(id+"|play",false);
        check(id+"||NA",false);
        check(id+"|play|NA|extra",false);
        check("",false);
        check(null,false);
        Console.WriteLine("Playback marker guard tests passed");return 0;
    }
}
