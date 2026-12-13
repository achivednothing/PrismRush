using System;
using System.Reflection;
class Guards {
    static int Main() {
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
        check(100000,60,60.02,1,1.02,true);Console.WriteLine("Final file and independent track guard tests passed");return 0;
    }
}
