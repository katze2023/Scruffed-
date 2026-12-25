// Set QUIET=1 to leave the owner in peace and watch his daily routine instead, and SEED=2, 3... for a different ten minutes.
// Plays ten minutes with a scripted cat against the real owner AI and missions, then prints what happened.
using System; using System.IO; using System.Linq; using System.Collections.Generic; using System.Reflection; using UnityEngine;
static class Sim{
 static void Set(object o,string p,object v){ var f=o.GetType().GetProperty(p); f.GetSetMethod(true).Invoke(o,new[]{v}); }
 public static void Run(){
  var cat=P.One<CatController>(); var owner=P.One<OwnerBrain>(); var game=P.One<GameManager>(); var mis=P.One<MissionDirector>(); var hud=P.One<Hud>();
  foreach(var g in GameObject.all.ToArray()) foreach(var c in g.comps.OfType<MonoBehaviour>().ToArray()) if(!(c is CatRig)){ if(!(c is OwnerRig)||true) P.Call(c,"Awake"); }
  foreach(var g in GameObject.all.ToArray()) foreach(var c in g.comps.OfType<HidingSpot>().ToArray()) P.Call(c,"OnEnable"); foreach(var g in GameObject.all.ToArray()) foreach(var c in g.comps.OfType<ClimbSurface>().ToArray()) P.Call(c,"OnEnable");
  foreach(var g in GameObject.all.ToArray()) foreach(var c in g.comps.OfType<MonoBehaviour>().ToArray()) if(!(c is CatRig)&&!(c is CatCamera)) P.Call(c,"Start");
  Action<string,string> icon=(f,nm)=>{ var t=(Texture2D)typeof(Hud).GetField(f,BindingFlags.NonPublic|BindingFlags.Instance).GetValue(hud); File.WriteAllText(nm+".pgm","P2\n64 64\n255\n"+string.Join(" ",Enumerable.Range(0,4096).Select(i=>((int)(t.px[(63-i/64)*64+i%64].a*255)).ToString()))); }; icon("star","star"); icon("arrow","arrow"); icon("dot","dot");
  var grid=typeof(OwnerBrain).GetField("grid",BindingFlags.NonPublic|BindingFlags.Instance).GetValue(owner); var bl=(bool[])typeof(PathGrid).GetField("blocked",BindingFlags.NonPublic|BindingFlags.Instance).GetValue(grid); int W=(int)typeof(PathGrid).GetField("width",BindingFlags.NonPublic|BindingFlags.Instance).GetValue(grid);
  Console.WriteLine("props "+game.Total+" map shapes "+(hud.mapFloors.Length+hud.mapWalls.Length+hud.mapFurniture.Length)+" hiding "+HidingSpot.All.Count+" free cells "+bl.Count(b=>!b)+"/"+bl.Length);
  for(int z=bl.Length/W-1;z>=0;z-=2)Console.WriteLine(string.Concat(Enumerable.Range(0,W).Select(x=>bl[z*W+x]?"#":".")));
  // every chore, marker and hiding spot must be reachable from everywhere
  var G=(PathGrid)grid; var path=new List<Vector3>(); int bad=0,n=0; var pts=owner.chores.Select(t=>t.transform.position).Concat(HidingSpot.All.Select(h=>h.transform.position)).ToArray();
  foreach(var a in pts)foreach(var b in pts){n++; if(!G.Find(a,b,path)){bad++;continue;} var e=path[path.Count-1]-b;e.y=0; if(e.magnitude>1.25f){Console.WriteLine("far from goal "+b.x+","+b.z+" by "+e.magnitude);bad++;}}
  foreach(var t in owner.chores){ var q=t.transform.position; if(!G.Find(pts[0],q,path))continue; var e=path[path.Count-1]-q;e.y=0; if(e.magnitude>.3f)Console.WriteLine("chore out of reach by "+e.magnitude.ToString("0.00")+": "+t.gameObject.name); }
  Console.WriteLine("paths "+n+" bad "+bad);
  // he looks through the glass next to the study doors, but not through the wall next to it
  { var at=owner.transform.position; var turn=owner.transform.rotation; var see=typeof(OwnerBrain).GetMethod("CanSee",BindingFlags.NonPublic|BindingFlags.Instance); Func<float,float,object> look=(z,to)=>{ owner.transform.position=new Vector3(1.2f,.015f,z); owner.transform.rotation=Quaternion.Euler(0,-90,0); return see.Invoke(owner,new object[]{new Vector3(-1.5f,.2f,to)}); };
   Console.WriteLine("sees through glass "+look(2.4f,2.2f)+", through a wall "+look(1.6f,1.4f)); owner.transform.position=at; owner.transform.rotation=turn; }
  // play: the cat is steered by a simple script
  var hv=typeof(CatController).GetField("horizontalVelocity",BindingFlags.NonPublic|BindingFlags.Instance); float dt=1/50f; var rnd=new System.Random(4); var seen=new Dictionary<string,float>(); var log=new List<string>(); OwnerBrain.State last=OwnerBrain.State.Chores; int stuck=0,still=0; var stops=new Dictionary<string,int>(); var pace=typeof(OwnerBrain).GetField("speed",BindingFlags.NonPublic|BindingFlags.Instance); Vector3 prev=owner.transform.position; string sub=null; string ban=null; float inFurniture=0; var bumps=new Dictionary<string,float>();
  Vector3 goal=new Vector3(3,0,1); var route=new List<Vector3>(); int asleepT=0,seatT=0; Action<Vector3> plan=g=>{ G.Find(cat.transform.position,g,route); }; float next=0; var cp=new List<Vector3>(); var names=GameObject.all.Where(g=>g.GetComponent<Toppleable>()!=null).ToList(); int k=0; UnityEngine.InputSystem.Keyboard.current=null;
  for(int i=0;i<50*600;i++){ Time.time+=dt;Time.unscaledTime+=dt;Time.deltaTime=dt;
   if(!cat.Held){ // wander, hide when wanted
     if(Time.time>next){ next=Time.time+(owner.Stars>0?6f:4f); goal=owner.Stars>0?HidingSpot.All[rnd.Next(HidingSpot.All.Count)].transform.position:(mis.HasMarker&&rnd.Next(3)==0?mis.marker.position:pts[rnd.Next(pts.Length)]); }
     if(i%25==0)plan(goal); while(route.Count>1&&new Vector2(route[0].x-cat.transform.position.x,route[0].z-cat.transform.position.z).magnitude<.15f)route.RemoveAt(0); var to=(route.Count>0?route[0]:goal)-cat.transform.position;to.y=0; float sp=owner.Stars>0?(cat.Exhausted?2.4f:4.2f):2.4f; Set(cat,"Stamina",Mathf.Clamp01(cat.Stamina+(sp>3&&to.magnitude>.2f?-dt/5:dt/6))); if(cat.Stamina<=0)Set(cat,"Exhausted",true);else if(cat.Stamina>.3f)Set(cat,"Exhausted",false);
     var v=to.magnitude>.15f?to.normalized*sp:Vector3.zero; hv.SetValue(cat,v); cat.transform.position=cat.transform.position+v*dt; if(v.magnitude>0)cat.transform.rotation=Quaternion.LookRotation(v);
     Set(cat,"Hidden",v.magnitude<.1f&&HidingSpot.At(cat.transform.position)!=null);
     if(Environment.GetEnvironmentVariable("QUIET")==null&&i%(50*9)==0&&names.Count>0&&owner.Stars==0){ var near=names.OrderBy(g=>(g.transform.position-cat.transform.position).magnitude).First(); names.Remove(near); game.OnToppled(near.name,"toppled",near.GetComponent<Toppleable>().points,near.transform.position);} }
   if(owner.Asleep)asleepT++; if(owner.Mood==OwnerBrain.State.Chores&&!owner.GetComponent<CharacterController>().enabled)seatT++;
   P.Call(owner,"Update"); if(Environment.GetEnvironmentVariable("QUIET")==null)P.Call(mis,"Update"); else if(owner.Asleep&&asleepT==200){ owner.HearCrash(new Vector3(6,0,-4.9f),10); log.Add("*** far crash while asleep: "+owner.Mood); owner.HearCrash(owner.transform.position+new Vector3(0,0,1),20); log.Add("*** near crash while asleep: "+owner.Mood); }
   if(cat.transform.position.y>.02f&&!cat.Held){var p=cat.transform.position;p.y=.015f;cat.transform.position=p;}
   var key=owner.Mood.ToString(); { var ch=(Chore)typeof(OwnerBrain).GetField("chore",BindingFlags.NonPublic|BindingFlags.Instance).GetValue(owner); var k2=ch==null?"":"  at: "+ch.gameObject.name; if((bool)typeof(OwnerBrain).GetField("arrived",BindingFlags.NonPublic|BindingFlags.Instance).GetValue(owner)&&owner.Mood==OwnerBrain.State.Chores)seen[k2]=(seen.ContainsKey(k2)?seen[k2]:0)+dt; } seen[key]=(seen.ContainsKey(key)?seen[key]:0)+dt;
   if(owner.Mood!=last){log.Add(Time.time.ToString("0.0")+" "+last+"->"+owner.Mood+" stars "+owner.Stars);last=owner.Mood;}
   if(game.Subtitle!=sub){sub=game.Subtitle;log.Add(Time.time.ToString("0.0")+"   \""+sub+"\"");} if(game.BannerTitle+game.BannerText!=ban){ban=game.BannerTitle+game.BannerText;log.Add(Time.time.ToString("0.0")+" *** "+game.BannerTitle+": "+game.BannerText);}
   // wants to walk but goes nowhere
   if(i%50==0){ var now=owner.transform.position; if((float)pace.GetValue(owner)>.5f&&owner.GetComponent<CharacterController>().enabled&&(now-prev).magnitude<.12f){ stuck++; if(++still>1){var at=now.x.ToString("0.0")+","+now.z.ToString("0.0")+" while "+owner.Mood;stops[at]=(stops.ContainsKey(at)?stops[at]:0)+1;} } else still=0; prev=now; }
   var q0=owner.transform.position; foreach(var c in Physics.OverlapCapsule(q0+Vector3.up*.42f,q0+Vector3.up*1.5f,.14f)) if(c.attachedRigidbody==null&&owner.GetComponent<CharacterController>().enabled){inFurniture+=dt;var at=c.gameObject.name+" "+q0.x.ToString("0.0")+","+q0.z.ToString("0.0")+" while "+owner.Mood;bumps[at]=(bumps.ContainsKey(at)?bumps[at]:0)+dt;break;}
  }
  foreach(var b in bumps.OrderByDescending(x=>x.Value).Take(8))Console.WriteLine("bump "+b.Key+" "+b.Value.ToString("0.0")+"s");
  foreach(var b in stops.OrderByDescending(x=>x.Value).Take(8))Console.WriteLine("stuck at "+b.Key+" "+b.Value+"s");
  foreach(var l in log.Where(z=>z.Contains("***")))Console.WriteLine(l); Console.WriteLine("... "+log.Count+" events"); Console.WriteLine("asleep "+asleepT/50+"s, seated or lying "+seatT/50+"s"); foreach(var s in seen)Console.WriteLine(s.Key+" "+s.Value.ToString("0")+"s"); Console.WriteLine("owner more than 8 cm into furniture "+inFurniture.ToString("0.0")+"s, stuck "+stuck+"s, toppled "+game.Toppled+", treats "+game.Treats);
 } }
