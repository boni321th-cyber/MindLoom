"use client";
import { useMemo, useRef, useState } from "react";

type Q = { q:string; o:string[]; a:number; skill:string; why:string; wrongErrors:(string|null)[] };
const BANK: Record<string,{label:string; qs:Q[]}> = {
 mathematics:{label:"গণিত",qs:[
 {q:"3x + 5 = 20 হলে x কত?",o:["3","5","8","15"],a:1,skill:"linear-equations",wrongErrors:["calculation","formula","reasoning",null],why:"3x = 15, তাই x = 5।"},
 {q:"ত্রিভুজের তিন অন্তঃকোণের সমষ্টি কত?",o:["90°","180°","270°","360°"],a:1,skill:"triangle-angle-sum",wrongErrors:["concept",null,"concept","concept"],why:"ত্রিভুজের অন্তঃকোণের সমষ্টি ১৮০°।"}]},
 physics:{label:"পদার্থবিজ্ঞান",qs:[
 {q:"বেগের SI একক কোনটি?",o:["m/s","m/s²","kg·m","N"],a:0,skill:"speed-units",wrongErrors:[null,"unit","unit","concept"],why:"বেগ = সরণ ÷ সময়; একক m/s।"},
 {q:"ভর 2 kg, ত্বরণ 3 m/s² হলে বল কত?",o:["1.5 N","5 N","6 N","9 N"],a:2,skill:"newtons-second-law",wrongErrors:["formula","calculation",null,"calculation"],why:"F = ma = 2 × 3 = 6 N।"}]},
 chemistry:{label:"রসায়ন",qs:[
 {q:"২৫°C তাপমাত্রায় বিশুদ্ধ পানির pH প্রায় কত?",o:["3","5","7","14"],a:2,skill:"ph-scale",wrongErrors:["concept","concept",null,"concept"],why:"বিশুদ্ধ পানি নিরপেক্ষ; pH প্রায় ৭।"},
 {q:"NaCl কোন ধরনের যৌগ?",o:["সমযোজী","আয়নিক","ধাতব","জৈব"],a:1,skill:"chemical-bonding",wrongErrors:["concept",null,"concept","concept"],why:"সোডিয়াম ও ক্লোরাইড আয়নের আকর্ষণে NaCl গঠিত।"}]},
 biology:{label:"জীববিজ্ঞান",qs:[
 {q:"কোষের শক্তি উৎপাদনের প্রধান অঙ্গাণু কোনটি?",o:["রাইবোজোম","মাইটোকন্ড্রিয়া","গলজি বডি","নিউক্লিয়াস"],a:1,skill:"cell-organelles",wrongErrors:["concept",null,"concept","concept"],why:"মাইটোকন্ড্রিয়ায় অধিকাংশ ATP উৎপন্ন হয়।"},
 {q:"সালোকসংশ্লেষণে কোন গ্যাস ব্যবহৃত হয়?",o:["অক্সিজেন","নাইট্রোজেন","কার্বন ডাই-অক্সাইড","হাইড্রোজেন"],a:2,skill:"photosynthesis",wrongErrors:["concept","concept",null,"concept"],why:"উদ্ভিদ CO₂ ও পানি ব্যবহার করে শর্করা তৈরি করে।"}]},
 geography:{label:"ভূগোল",qs:[
 {q:"পৃথিবীর বৃহত্তম মহাসাগর কোনটি?",o:["আটলান্টিক","ভারত","প্রশান্ত","দক্ষিণ"],a:2,skill:"world-oceans",wrongErrors:["concept","concept",null,"concept"],why:"প্রশান্ত মহাসাগর পৃথিবীর বৃহত্তম মহাসাগর।"},
 {q:"বায়ুমণ্ডলে সবচেয়ে বেশি কোন গ্যাস?",o:["অক্সিজেন","নাইট্রোজেন","কার্বন ডাই-অক্সাইড","আর্গন"],a:1,skill:"atmosphere",wrongErrors:["concept",null,"concept","concept"],why:"শুষ্ক বায়ুর প্রায় ৭৮% নাইট্রোজেন।"}]},
 ict:{label:"তথ্য ও যোগাযোগ প্রযুক্তি",qs:[
 {q:"CPU-এর প্রধান কাজ কী?",o:["নির্দেশ নির্বাহ ও তথ্য প্রক্রিয়াকরণ","ছবি ছাপানো","বিদ্যুৎ সংরক্ষণ","ইন্টারনেট সংযোগ"],a:0,skill:"computer-basics",wrongErrors:[null,"concept","concept","concept"],why:"CPU নির্দেশনা নির্বাহ ও গাণিতিক-যৌক্তিক কাজ করে।"},
 {q:"বাইনারি পদ্ধতিতে কোন অঙ্ক দুটি ব্যবহৃত হয়?",o:["0 ও 1","1 ও 2","0 থেকে 7","0 থেকে 9"],a:0,skill:"number-systems",wrongErrors:[null,"concept","concept","concept"],why:"বাইনারি পদ্ধতির ভিত্তি ২; অঙ্ক ০ ও ১।"}]},
 statistics:{label:"পরিসংখ্যান",qs:[
 {q:"2, 4, 6 সংখ্যাগুলোর গড় কত?",o:["3","4","5","6"],a:1,skill:"arithmetic-mean",wrongErrors:["calculation",null,"calculation","calculation"],why:"(২ + ৪ + ৬) ÷ ৩ = ৪।"},
 {q:"3, 5, 5, 8 উপাত্তের প্রচুরক কত?",o:["3","5","5.25","8"],a:1,skill:"mode",wrongErrors:["concept",null,"calculation","concept"],why:"৫ সবচেয়ে বেশি বার এসেছে; তাই প্রচুরক ৫।"}]},
 economics:{label:"অর্থনীতি",qs:[
 {q:"অন্যান্য বিষয় অপরিবর্তিত থাকলে দাম বাড়লে সাধারণত চাহিদা কী হয়?",o:["বাড়ে","কমে","একই থাকে","শূন্য হয়"],a:1,skill:"law-of-demand",wrongErrors:["concept",null,"concept","concept"],why:"দাম ও চাহিদার পরিমাণের মধ্যে সাধারণত বিপরীত সম্পর্ক থাকে।"},
 {q:"ত্যাগ করা সর্বোত্তম বিকল্পের মূল্য কী?",o:["মোট আয়","সুযোগ ব্যয়","মুনাফা","সরবরাহ"],a:1,skill:"opportunity-cost",wrongErrors:["concept",null,"concept","concept"],why:"ত্যাগ করা পরবর্তী সর্বোত্তম বিকল্পের মূল্যই সুযোগ ব্যয়।"}]},
 bangla:{label:"বাংলা",qs:[
 {q:"‘অম্লান’ শব্দের বিপরীতার্থক কোনটি?",o:["মলিন","উজ্জ্বল","স্নিগ্ধ","নির্মল"],a:0,skill:"bangla-antonyms",wrongErrors:[null,"concept","concept","concept"],why:"অম্লান অর্থ মলিন নয়; বিপরীত শব্দ মলিন।"},
 {q:"যে উপকারীর উপকার স্বীকার করে—এক কথায় কী?",o:["কৃতঘ্ন","কৃতজ্ঞ","নির্লোভ","পরোপকারী"],a:1,skill:"bangla-vocabulary",wrongErrors:["concept",null,"concept","concept"],why:"উপকারীর উপকার স্বীকার করে যে, সে কৃতজ্ঞ।"}]},
 english:{label:"English",qs:[
 {q:"Choose the correct past tense: “She ___ yesterday.”",o:["go","goes","went","going"],a:2,skill:"english-verb-tense",wrongErrors:["concept","concept",null,"concept"],why:"“Yesterday” indicates past time; “go” becomes “went”."},
 {q:"Which word is an adjective: “The blue bird sings”?",o:["The","blue","bird","sings"],a:1,skill:"english-parts-of-speech",wrongErrors:["concept",null,"concept","concept"],why:"“Blue” describes the noun “bird”, so it is an adjective."}]},
 electronics:{label:"Electronics",qs:[
 {q:"বৈদ্যুতিক রোধের SI একক কী?",o:["ভোল্ট","অ্যাম্পিয়ার","ওহম","ওয়াট"],a:2,skill:"resistance-units",wrongErrors:["unit","unit",null,"concept"],why:"রোধের SI একক ওহম (Ω)।"},
 {q:"সিরিজ বর্তনীতে প্রতিটি উপাদানে কী একই থাকে?",o:["ভোল্টেজ","কারেন্ট","রোধ","ক্ষমতা"],a:1,skill:"series-circuits",wrongErrors:["concept",null,"concept","concept"],why:"সিরিজ বর্তনীতে প্রতিটি উপাদানের মধ্য দিয়ে একই কারেন্ট যায়।"}]},
 astronomy:{label:"Astronomy",qs:[
 {q:"সৌরজগতের কেন্দ্রীয় নক্ষত্র কোনটি?",o:["সিরিয়াস","সূর্য","ধ্রুবতারা","প্রক্সিমা সেন্টরি"],a:1,skill:"solar-system",wrongErrors:["concept",null,"concept","concept"],why:"সূর্য সৌরজগতের কেন্দ্রীয় নক্ষত্র।"},
 {q:"পৃথিবীর একমাত্র প্রাকৃতিক উপগ্রহ কোনটি?",o:["মঙ্গল","টাইটান","চাঁদ","ইউরোপা"],a:2,skill:"natural-satellites",wrongErrors:["concept","concept",null,"concept"],why:"চাঁদ পৃথিবীর একমাত্র প্রাকৃতিক উপগ্রহ।"}]},
 music:{label:"Music",qs:[
 {q:"সাধারণ মেজর স্কেলে কয়টি ভিন্ন স্বর থাকে?",o:["5","6","7","8"],a:2,skill:"major-scale",wrongErrors:["concept","concept",null,"concept"],why:"মেজর স্কেলে সাতটি ভিন্ন স্বর থাকে।"},
 {q:"সঙ্গীতে তাল প্রধানত কী সংগঠিত করে?",o:["ছন্দ ও সময়বিন্যাস","শুধু সুরের উচ্চতা","শুধু শব্দের জোর","বাদ্যযন্ত্রের আকার"],a:0,skill:"rhythm-and-meter",wrongErrors:[null,"concept","concept","concept"],why:"তাল সঙ্গীতের সময়বিন্যাস ও ছন্দের কাঠামো নির্ধারণ করে।"}]}
};
export default function PracticePage(){
 const [sid,setSid]=useState("mathematics"),[active,setActive]=useState(false),[session,setSession]=useState<string|null>(null);
 const [idx,setIdx]=useState(0),[choice,setChoice]=useState<number|null>(null),[score,setScore]=useState(0),[saved,setSaved]=useState(0);
 const [feedback,setFeedback]=useState(""),[error,setError]=useState(""),[busy,setBusy]=useState(false),[done,setDone]=useState(false),[finalAnswerSaved,setFinalAnswerSaved]=useState(false);
 const startedAt=useRef(0), subject=BANK[sid], question=subject.qs[idx];
 async function start(){
  setBusy(true);setError("");
  try{const r=await fetch("/api/progress/sessions",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({subject:sid,topic_key:"diagnostic-"+sid,topic_title:subject.label+" diagnostic practice",level:"beginner"})});
   const d=await r.json();if(!r.ok||!d.session?.id)throw new Error(d.detail||"শুরু করা যায়নি। শিক্ষার্থী অ্যাকাউন্টে সাইন ইন করো।");
   setSession(d.session.id);setIdx(0);setChoice(null);setScore(0);setSaved(0);setFeedback("");setActive(true);setDone(false);setFinalAnswerSaved(false);startedAt.current=Date.now();
  }catch(e){setError(e instanceof Error?e.message:"সংযোগ সমস্যা হয়েছে।");}finally{setBusy(false);}
 }
 async function submit(){
  if(choice===null||!session||busy)return;setBusy(true);setError("");
  const correct=choice===question.a;
  try{const r=await fetch("/api/progress/attempts",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({session_id:session,subject:sid,topic_key:"diagnostic-"+sid,skill_key:question.skill,is_correct:correct,error_code:correct?null:(question.wrongErrors[choice]||"other"),difficulty:"beginner",response_time_ms:Math.max(0,Date.now()-startedAt.current)})});
   const d=await r.json();if(!r.ok||!d.ok)throw new Error(d.detail||"উত্তর সংরক্ষণ হয়নি। আবার চেষ্টা করো।");
   setSaved(v=>v+1);if(correct)setScore(v=>v+1);setFeedback((correct?"সঠিক উত্তর। ":"উত্তরটি সঠিক নয়। ")+"সঠিক উত্তর: "+question.o[question.a]+"। "+question.why);
   if(idx===subject.qs.length-1){setFinalAnswerSaved(true);const c=await fetch("/api/progress/sessions/"+session+"/complete",{method:"POST"});const completed=await c.json().catch(()=>({}));if(!c.ok||!completed.ok){setError("উত্তরটি সংরক্ষিত হয়েছে, কিন্তু সেশন সম্পন্ন করা যায়নি। নিচের বোতামে আবার চেষ্টা করো।");}else{setDone(true);}}
   else{setIdx(v=>v+1);setChoice(null);startedAt.current=Date.now();}
  }catch(e){setError(e instanceof Error?e.message:"সংরক্ষণে সমস্যা হয়েছে।");}finally{setBusy(false);}
 }
 async function retryCompletion(){if(!session||busy)return;setBusy(true);setError("");try{const r=await fetch("/api/progress/sessions/"+session+"/complete",{method:"POST"});const d=await r.json().catch(()=>({}));if(!r.ok||!d.ok)throw new Error(d.detail||"সেশন সম্পন্ন করা যায়নি। আবার চেষ্টা করো।");setDone(true);}catch(e){setError(e instanceof Error?e.message:"সেশন সম্পন্ন করা যায়নি।");}finally{setBusy(false);}}
 return <main className="practice-shell">
  <header className="practice-header"><a href="/" className="practice-brand">MindLoom</a><nav><a href="/progress">আমার অগ্রগতি</a><a href="/">শেখার ঘর</a></nav></header>
  <section className="practice-intro"><p className="progress-eyebrow">LEARN · PRACTISE · IMPROVE</p><h1>নিজেকে যাচাই করো</h1><p>বিষয় বেছে নিয়ে অনুশীলন করো। প্রতিটি উত্তর যাচাই করে তোমার শিক্ষার্থী অ্যাকাউন্টে সংরক্ষণ করা হবে।</p></section>
  {!active?<section className="practice-card"><label htmlFor="practice-subject">বিষয় নির্বাচন</label><select id="practice-subject" value={sid} onChange={e=>setSid(e.target.value)}>{Object.entries(BANK).map(([id,s])=><option key={id} value={id}>{s.label}</option>)}</select><p className="practice-meta">এই অনুশীলনে ২টি বহুনির্বাচনী প্রশ্ন থাকবে। প্রতিটি উত্তরের পর ব্যাখ্যা দেখানো হবে।</p><button className="practice-primary" onClick={start} disabled={busy}>{busy?"শুরু হচ্ছে…":"অনুশীলন শুরু করো"}</button></section>
  :done?<section className="practice-card practice-result"><p className="progress-eyebrow">PRACTICE COMPLETED</p><h2>অনুশীলন সম্পন্ন হয়েছে</h2><strong className="practice-score">{score} / {subject.qs.length}</strong><p>সঠিক উত্তর: {score}টি · সংরক্ষিত উত্তর: {saved}টি</p><p className="practice-feedback" role="status">{feedback}</p><p className="practice-meta">ফলাফল তোমার শেখার অগ্রগতিতে যুক্ত হয়েছে।</p><button className="practice-primary" onClick={()=>{setActive(false);setDone(false);setSession(null);}}>আরেকটি বিষয় অনুশীলন করো</button><a className="practice-secondary" href="/progress">অগ্রগতি দেখো</a></section>
  :<section className="practice-card"><div className="practice-question-top"><span>{subject.label}</span><span>প্রশ্ন {idx+1} / {subject.qs.length}</span></div><div className="practice-track"><span style={{width:(idx/subject.qs.length*100)+"%"}}/></div><h2>{question.q}</h2><div className="practice-options">{question.o.map((o,i)=><button key={i} type="button" className={"practice-option"+(choice===i?" selected":"")} onClick={()=>setChoice(i)} disabled={busy}><span>{String.fromCharCode(65+i)}</span>{o}</button>)}</div>{feedback&&<p className="practice-feedback" role="status">{feedback}</p>}{finalAnswerSaved?<button className="practice-primary" onClick={retryCompletion} disabled={busy}>{busy?"সেশন সম্পন্ন হচ্ছে…":"সেশন সম্পন্ন করার চেষ্টা"}</button>:<button className="practice-primary" onClick={submit} disabled={choice===null||busy}>{busy?"উত্তর সংরক্ষণ হচ্ছে…":idx===subject.qs.length-1?"উত্তর জমা দিয়ে শেষ করো":"উত্তর যাচাই ও পরের প্রশ্ন"}</button>}<p className="practice-meta">সংরক্ষিত উত্তর: {saved} · সঠিক: {score}</p></section>}
  {error&&<p className="progress-error" role="alert">{error}</p>}<p className="practice-footnote">ফলাফল ব্যক্তিগত শিক্ষার্থী অ্যাকাউন্টে সংরক্ষিত হয়; অন্য শিক্ষার্থীর ব্যক্তিগত উত্তর এখানে দেখানো হয় না।</p>
 </main>;
}
