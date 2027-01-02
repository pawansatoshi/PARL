'use strict';
(()=>{
 const format=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Kolkata',day:'numeric',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:true});
 const day=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Kolkata',day:'numeric',month:'short',year:'numeric'});
 function ist(v){if(!v)return 'Time unavailable';if(typeof v==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(v))return day.format(new Date(v+'T00:00:00Z'))+' (date only)';if(typeof v==='string'&&!/T.*(?:Z|[+-]\d\d:\d\d)$/i.test(v))return v;let d=new Date(v);return Number.isFinite(+d)?format.format(d).replace(/\b(am|pm)\b/gi,x=>x.toUpperCase())+' IST':'Time unavailable'}
 window.PARLTime={ist,now:()=>ist(new Date())};
})();
