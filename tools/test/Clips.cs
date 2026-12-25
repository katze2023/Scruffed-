// Acts out short scenes with the real controllers and records every bone, so that movement can be watched outside Unity.
// Run with MOTION=1 (all scenes) or MOTION=trot,jump. Writes motion.txt (one line per frame) for flipbook.py and preview.py.
using System; using System.IO; using System.Linq; using System.Collections.Generic; using System.Reflection; using UnityEngine; using UnityEngine.InputSystem;
static class Clips{
 static readonly Dictionary<string,B> keys=new Dictionary<string,B>();
 static void Key(string n,bool down){ var b=keys[n]; b.wasPressedThisFrame=down&&!b.isPressed; b.isPressed=down; }
 static void Tap(string n){ keys[n].wasPressedThisFrame=true; }
 static Transform Bone(Transform root,string n){ foreach(var g in GameObject.all){ if(g.name!=n)continue; for(var t=g.transform;t!=null;t=t.parent)if(t==root)return g.transform; } return null; }
 static List<Transform> catBones,ownerBones;
 static string Frame(string name,Transform bottle){ var l=new System.Text.StringBuilder(name); foreach(var t in catBones.Concat(ownerBones).Concat(new[]{bottle})){ var z=t.position; var r=t.rotation; l.Append("|"+P.F(z)+" "+P.F(r*Vector3.right)+" "+P.F(r*Vector3.up)+" "+P.F(r*Vector3.forward)); } return l.ToString(); }
 public static void Run(){
  var cat=P.One<CatController>(); var owner=P.One<OwnerBrain>(); var rig=P.One<CatRig>(); var man=P.One<OwnerRig>(); var game=P.One<GameManager>();
  foreach(var g in GameObject.all.ToArray()) foreach(var c in g.comps.OfType<MonoBehaviour>().ToArray()){ P.Call(c,"Awake"); if(c is SoftFloor||c is HidingSpot||c is ClimbSurface)P.Call(c,"OnEnable"); }
  foreach(var g in GameObject.all.ToArray()) foreach(var c in g.comps.OfType<MonoBehaviour>().ToArray()) if(!(c is CatCamera))P.Call(c,"Start");
  catBones=File.ReadAllLines("skeleton.txt").Select(l=>Bone(rig.transform,l.Split('|')[0])).ToList(); ownerBones=File.ReadAllLines("skeleton_owner.txt").Select(l=>Bone(man.transform,l.Split('|')[0])).ToList();
  var kb=new Keyboard(); foreach(var f in typeof(Keyboard).GetFields().Where(f=>f.FieldType==typeof(B))){ var b=new B(); f.SetValue(kb,b); keys[f.Name]=b; } Keyboard.current=kb; Mouse.current=new Mouse{leftButton=new B(),delta=new V()}; Cursor.lockState=CursorLockMode.Locked;
  var want=Environment.GetEnvironmentVariable("MOTION").Split(','); bool all=want[0]=="1"; float dt=1/60f; var steps=new List<string>(); int often=int.Parse(Environment.GetEnvironmentVariable("EVERY")??"0");
  using(var o=new StreamWriter("motion.txt")) using(var fo=new StreamWriter("motion_faces.txt")){
   // name, seconds, frames between records, start (x, z, angle), what happens at time t, and whether the owner plays along
   Action<string,float,int,Vector3,Action<float,int>,bool> scene=(name,seconds,every,at,act,withOwner)=>{ if(!all&&!want.Contains(name))return; if(often>0)every=often;
    foreach(var k in keys.Values){k.isPressed=k.wasPressedThisFrame=false;} Mouse.current.leftButton.wasPressedThisFrame=false; typeof(CatController).GetField("stillTime",BindingFlags.NonPublic|BindingFlags.Instance).SetValue(cat,0f); if(cat.Held)cat.Drop(Vector3.zero);
    cat.transform.position=new Vector3(at.x,.015f,at.y); cat.transform.rotation=Quaternion.Euler(0,at.z,0); cat.cameraTransform.rotation=Quaternion.Euler(18,at.z,0); typeof(CatController).GetField("horizontalVelocity",BindingFlags.NonPublic|BindingFlags.Instance).SetValue(cat,Vector3.zero); typeof(CatController).GetField("verticalVelocity",BindingFlags.NonPublic|BindingFlags.Instance).SetValue(cat,0f); typeof(CatController).GetProperty("Sneaking").GetSetMethod(true).Invoke(cat,new object[]{false}); rig.Regroup(); rig.Doing=CatRig.Idle.Stand; if(!withOwner)owner.Forgive();
    int n=0; for(int i=0;i<seconds*60;i++){ Time.time+=dt;Time.unscaledTime+=dt;Time.deltaTime=dt; foreach(var k in keys.Values)k.wasPressedThisFrame=false; Mouse.current.leftButton.wasPressedThisFrame=false; act(i*dt,i); if(withOwner)P.Call(owner,"Update"); P.Call(cat.GetComponent<CatVoice>(),"Update"); P.Call(cat,"Update");
     if(i%every==0){ o.WriteLine(Frame(name+"_"+(n++).ToString("000"),man.carried.transform)); fo.WriteLine(name+"_"+(n-1).ToString("000")+"|"+P.Faces()); } }
    steps.Add(name+" "+n); };
   Vector3 hall=new Vector3(1.05f,-4.6f,0), living=new Vector3(3f,-2.5f,0);
   scene("gaits",5.4f,3,living,(t,i)=>{ cat.walkSpeed=t<1.4f?.8f:2.3f; Key("wKey",t<4.6f); Key("leftShiftKey",t>2.6f&&t<4.6f); },false); cat.walkSpeed=2.3f;
   scene("walk",2.2f,3,living,(t,i)=>{ Key("wKey",true); typeof(CatController).GetField("walkSpeed").SetValue(cat,.8f); if(i==131)cat.walkSpeed=2.3f; },false);
   scene("trot",2f,3,living,(t,i)=>{ cat.walkSpeed=2.3f; Key("wKey",t<1.6f); },false);
   scene("run",2.2f,2,living,(t,i)=>{ Key("wKey",true); Key("leftShiftKey",true); },false);
   scene("sneak",2.4f,4,living,(t,i)=>{ if(i==2)Tap("cKey"); Key("wKey",t>.3f); },false);
   scene("turn",2.4f,3,living,(t,i)=>{ Key("wKey",t<1.1f||t>1.6f); Key("leftShiftKey",t<1.6f); Key("dKey",t>1.1f&&t<1.7f); },false);
   scene("jump",1.6f,2,living,(t,i)=>{ Key("wKey",true); if(i==30)Tap("spaceKey"); },false);
   scene("swipe",1f,2,living,(t,i)=>{ if(i==12)Mouse.current.leftButton.wasPressedThisFrame=true; },false);
   scene("sit",9f,3,living,(t,i)=>{ if(i==0)typeof(CatController).GetField("stillTime",BindingFlags.NonPublic|BindingFlags.Instance).SetValue(cat,3f); if(i==200)typeof(CatController).GetField("stillTime",BindingFlags.NonPublic|BindingFlags.Instance).SetValue(cat,10.1f); if(i==400)typeof(CatController).GetField("stillTime",BindingFlags.NonPublic|BindingFlags.Instance).SetValue(cat,21.2f); },false);
   scene("idle",48f,30,living,(t,i)=>{},false);
   scene("nap",9f,10,living,(t,i)=>{ if(i==0)typeof(CatController).GetField("stillTime",BindingFlags.NonPublic|BindingFlags.Instance).SetValue(cat,30f); if(i==120)typeof(CatController).GetField("stillTime",BindingFlags.NonPublic|BindingFlags.Instance).SetValue(cat,42.1f); },false);
   scene("meow",1.4f,3,living,(t,i)=>{ if(i==10)Tap("qKey"); },false);
   scene("hiss",1.8f,3,living,(t,i)=>{ if(i==0){ owner.transform.position=cat.transform.position+new Vector3(.3f,0,1.6f); owner.transform.rotation=Quaternion.Euler(0,180,0); owner.HearCrash(cat.transform.position,60);} if(i==14)Tap("qKey"); },true);
   scene("held",2.4f,3,living,(t,i)=>{ if(i==0){ owner.transform.position=new Vector3(3.6f,.03f,-2.1f); typeof(OwnerBrain).GetMethod("Go",BindingFlags.NonPublic|BindingFlags.Instance).Invoke(owner,new object[]{OwnerBrain.State.Holding}); cat.PickUp(); } if(t>1.2f&&i%7==0)Tap("spaceKey"); },true);
   // The owner on his own: he walks where he is told and does what he is told
   var go=typeof(OwnerBrain).GetMethod("Go",BindingFlags.NonPublic|BindingFlags.Instance); Action<string,float,int,Vector3,Func<float,int,Vector3>,Action<float,OwnerRig.Motion[]>> man2=(name,seconds,every,at,move,act)=>{ if(!all&&!want.Contains(name))return; if(often>0)every=often;
    man.transform.position=new Vector3(at.x,.015f,at.y); man.transform.rotation=Quaternion.Euler(0,at.z,0); cat.transform.position=new Vector3(at.x+.15f,.015f,at.y+.75f); var speed=0f; int n=0; var v=Vector3.zero;
    for(int i=-60;i<seconds*60;i++){ Time.time+=dt; Time.deltaTime=dt; float t=Mathf.Max(0,i*dt); var want2=move(t,i); var to=Quaternion.Euler(0,want2.z,0); if(i==-60)man.transform.rotation=to; man.transform.rotation=Quaternion.Slerp(man.transform.rotation,to,1-Mathf.Exp(-7*dt)); speed=Mathf.MoveTowards(speed,i<0?0:want2.x,(want2.x>speed?5f:9f)*dt); v=Vector3.MoveTowards(v,man.transform.forward*speed,(speed>2?11f:45f)*dt); man.transform.position=man.transform.position+v*dt;
     var m=new[]{new OwnerRig.Motion{velocity=v,fall=-1,slide=speed>2?Mathf.Clamp01(((v-man.transform.forward*speed).magnitude-.7f)/1.6f):0,cat=cat.transform.position+Vector3.up*.15f}}; act(t,m); P.Call(man.voice,"Update"); man.Animate(dt,m[0]); if(i>=0&&i%every==0){ o.WriteLine(Frame(name+"_"+(n++).ToString("000"),man.carried.transform)); fo.WriteLine(name+"_"+(n-1).ToString("000")+"|"+P.Faces()); } }
    steps.Add(name+" "+n); };
   foreach(var g in GameObject.all) foreach(var c in g.comps.OfType<OwnerVoice>()) P.Call(c,"Awake");
   Vector3 floor=new Vector3(3.3f,-3f,0); Func<float,float,Func<float,int,Vector3>> keep=(sp,a)=>(t,i)=>new Vector3(sp,0,a); Action<float,OwnerRig.Motion[]> nothing=(t,m)=>{};
   man2("man_walk",2.4f,3,floor,keep(1.15f,0),nothing); man2("man_stroll",1.6f,3,floor,(t,i)=>new Vector3(t<.8f?1.15f:0,0,0),nothing);
   man2("man_run",2f,2,floor,keep(3.5f,0),(t,m)=>{m[0].mood=OwnerRig.Mood.Angry;m[0].temper=.8f;}); man2("man_corner",1.6f,2,floor,(t,i)=>new Vector3(3.3f,0,t<.8f?0:90),(t,m)=>{m[0].mood=OwnerRig.Mood.Angry;m[0].temper=.6f;});
   man2("man_grab",1.2f,2,floor,keep(0,0),(t,m)=>{ m[0].grab=t>.1f&&t<.7f?1:0; m[0].look=m[0].cat; m[0].mood=OwnerRig.Mood.Angry; m[0].temper=.5f; });
   man2("man_fall",2.4f,4,floor,(t,i)=>new Vector3(t<.3f?2.8f:0,0,0),(t,m)=>{ if(t>.3f){m[0].fall=(t-.3f)/2.1f;m[0].mood=OwnerRig.Mood.Hurt;} });
   man2("man_slip",2.6f,4,floor,(t,i)=>new Vector3(t<.3f?2.8f:0,0,0),(t,m)=>{ if(t>.3f){m[0].fall=(t-.3f)/2.3f;m[0].backwards=true;m[0].mood=OwnerRig.Mood.Hurt;} });
   man2("man_hold",1.2f,6,floor,keep(0,0),(t,m)=>{ m[0].holding=true; m[0].mood=OwnerRig.Mood.Angry; m[0].temper=.6f; cat.Dangle(man.Grip,man.transform.rotation,.3f,dt); m[0].look=cat.transform.position+Vector3.up*.2f; });
   man2("man_acts",12.9f,60,floor,keep(0,0),(t,m)=>{ m[0].act=(OwnerRig.Act)(int)Mathf.Clamp(t+.85f,0,12); if(m[0].act==OwnerRig.Act.Type||m[0].act==OwnerRig.Act.Lounge){m[0].sit=1;m[0].seatHeight=.5f;} if(m[0].act==OwnerRig.Act.Scrub)m[0].crouching=true; });
   man2("man_peek",1f,10,floor,keep(0,0),(t,m)=>{m[0].peeking=true;m[0].mood=OwnerRig.Mood.Angry;m[0].temper=.3f;m[0].look=man.transform.position+man.transform.forward*.9f+Vector3.up*.2f;}); man2("man_winded",1f,10,floor,keep(0,0),(t,m)=>{m[0].winded=true;}); man2("man_flinch",.6f,6,floor,keep(0,0),(t,m)=>{m[0].recoil=1;m[0].mood=OwnerRig.Mood.Shocked;m[0].look=m[0].cat;});
   man2("man_talk",2f,6,floor,keep(0,0),(t,m)=>{ if(t<.01f)man.voice.Say("Why is there a horse in my hallway?"); }); man2("man_sleep",.4f,12,floor,keep(0,0),(t,m)=>{m[0].lie=1;m[0].seatHeight=.7f;m[0].mood=OwnerRig.Mood.Asleep;});
  }
  Console.WriteLine("recorded "+string.Join(", ",steps.ToArray())); } }
