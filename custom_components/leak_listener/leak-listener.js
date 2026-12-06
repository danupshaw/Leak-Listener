/* Leak Listener development UI. All text is inserted as textContent. */
class LeakListenerCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode: "open"});
    this._hidden = new Set();
    try { this._hidden = new Set(JSON.parse(localStorage.getItem("leak-listener-hidden-v1") || "[]")); } catch (_) {}
    this._filter = "";
    this._sort = "name";
    this._ruleDrafts = new Map();
  }
  setConfig(config) { this.config = config; this.render(); }
  set hass(hass) {
    this._hass = hass;
    const status = hass.states["sensor.leak_listener_status"];
    const signature = JSON.stringify(status ? [status.state, status.attributes] : null);
    if (signature !== this._signature) {
      this._signature = signature;
      if (!this.shadowRoot.querySelector("dialog[open]") && !this.shadowRoot.activeElement?.matches("input,textarea,select")) this.render();
    }
  }
  getCardSize() { return 5; }
  save() {
    try { localStorage.setItem("leak-listener-hidden-v1", JSON.stringify([...this._hidden])); } catch (_) {}
    window.dispatchEvent(new Event("leak-listener-selection"));
    this.render();
  }
  connectedCallback() {
    this._listener = () => {
      try { this._hidden = new Set(JSON.parse(localStorage.getItem("leak-listener-hidden-v1") || "[]")); } catch (_) {}
      this.render();
    };
    window.addEventListener("leak-listener-selection", this._listener);
  }
  disconnectedCallback() { window.removeEventListener("leak-listener-selection", this._listener); }
  el(tag, text, cls) {
    const e = document.createElement(tag);
    if (text !== undefined) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  }
  button(text, fn) {
    const b = this.el("button", text);
    b.type = "button";
    b.onclick = fn;
    return b;
  }
  async command(service, data={}) {
    try { await this._hass.callService("leak_listener", service, data); }
    catch (err) { alert("Leak Listener: " + (err.message || err)); }
  }
  async ws(type, data={}) {
    try { return await this._hass.callWS({type,...data}); }
    catch(err) { alert("Leak Listener: "+(err.message||err)); throw err; }
  }
  async jpeg(file) {
    if (!file || file.size > 40*1024*1024) throw new Error("Choose a photo smaller than 40 MB.");
    const url=URL.createObjectURL(file);
    try {
      const img=new Image(); img.src=url;
      await img.decode();
      const canvas=document.createElement("canvas");
      const scale=Math.min(1,1600/Math.max(img.naturalWidth,img.naturalHeight));
      canvas.width=Math.max(1,Math.round(img.naturalWidth*scale));
      canvas.height=Math.max(1,Math.round(img.naturalHeight*scale));
      const ctx=canvas.getContext("2d");ctx.fillStyle="#fff";ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(img,0,0,canvas.width,canvas.height);
      for(const quality of [.85,.72,.55,.4,.25]){
        const value=canvas.toDataURL("image/jpeg",quality).split(",")[1];
        if(value && value.length<=790000)return value;
      }
      throw new Error("Could not compress the photo; choose a smaller image.");
    } finally { URL.revokeObjectURL(url); }
  }
  openPhoto(row, src) {
    const dialog=this.el("dialog");
    dialog.style.cssText="max-width:min(95vw,900px);max-height:90vh;border:0;border-radius:12px;padding:12px;background:var(--card-background-color);color:var(--primary-text-color);";
    const image=this.el("img");image.src=src;image.alt=row.name+" location photo";image.style.cssText="display:block;max-width:100%;max-height:73vh;object-fit:contain;margin:auto;";
    const close=this.button("Close",()=>dialog.close());
    dialog.append(this.el("h3",row.name+" · "+row.area),image,close);
    this.shadowRoot.append(dialog);
    dialog.addEventListener("close",()=>{dialog.remove();this.render();},{once:true});dialog.showModal();
  }
  photo(row, parent, editable=false) {
    if (!row.photo_key) return;
    const box=this.el("div",undefined,"photo-box");
    parent.append(box);
    if(row.photo_version){
      const image=this.el("img");image.alt=row.name+" location";image.className="thumb";
      const btn=this.button("",()=>{if(image.src)this.openPhoto(row,image.src);});btn.setAttribute("aria-label","Enlarge photo of "+row.name);btn.className="photo-button";btn.append(image);box.append(btn);
      const key=row.photo_key+":"+row.photo_version;
      let promise=LeakListenerCard.photoCache.get(key);
      if(!promise){
        promise=this._hass.callWS({type:"leak_listener/photo/get",key:row.photo_key});
        LeakListenerCard.photoCache.set(key,promise);
        if(LeakListenerCard.photoCache.size>150)LeakListenerCard.photoCache.delete(LeakListenerCard.photoCache.keys().next().value);
      }
      promise.then(result=>{if(result?.jpeg)image.src="data:image/jpeg;base64,"+result.jpeg;else btn.remove();}).catch(()=>{LeakListenerCard.photoCache.delete(key);btn.replaceChildren(this.el("span","Photo unavailable"));});
    }else if(editable)box.append(this.el("p","No location photo yet","muted small"));
    if(editable && this._hass.user?.is_admin){
      const file=this.el("input");file.type="file";file.accept="image/*";file.hidden=true;
      file.onchange=async()=>{
        try {const jpeg=await this.jpeg(file.files[0]);await this.ws("leak_listener/photo/change",{key:row.photo_key,operation:"save",jpeg});}
        catch(err){alert("Photo upload failed: "+(err.message||err));}finally{file.value="";}
      };
      const controls=this.el("div",undefined,"row");
      controls.append(this.button(row.photo_version?"Replace photo":"Take or upload photo",()=>file.click()),file);
      if(row.photo_version)controls.append(this.button("Remove photo",async()=>{if(confirm("Remove this location photo?"))try{await this.ws("leak_listener/photo/change",{key:row.photo_key,operation:"delete"});}catch(_){};}));
      box.append(controls);
    }
  }
  async ruleAction(rule, operation, extra={}) {
    try{await this.ws("leak_listener/rule/change",{rule:rule.id,operation,...extra});this._ruleDrafts.delete(rule.id);this.render();}catch(_){}
  }
  rules(card,a){
    card.append(this.el("p","These are Leak Listener's built-in alert automations, not separate Home Assistant automation entities. Monitoring and persistent HA safety notices remain active even when a delivery rule is paused or deleted.","muted"));
    const names={phone:"Critical phone push",tablet:"Tablet push",text:"Backup text",voice:"Alexa announcements",lights:"Short light flashes"};
    const rules=a.rules||[],targets=a.notification_targets||{};
    if(!rules.length){card.append(this.el("p","Automation controls unavailable. Update/restart the integration.","warn"));return;}
    for(const rule of rules){
      const item=this.el("div",undefined,"item");
      const line=this.el("div",undefined,"row");
      line.append(this.el("strong",rule.label,"grow"),this.el("span",rule.status==="active"?"Enabled":rule.status==="paused"?"Paused":"Deleted",rule.status==="active"?"good":"warn"));
      item.append(line,this.el("p",rule.description,"muted small"));
      if(rule.status==="active" && !rule.channels.some(ch=>(targets[ch]||[]).length))item.append(this.el("p","No configured delivery destinations; HA persistent notice only.","warn small"));
      if(rule.status!=="deleted"){
        const draft=this._ruleDrafts.get(rule.id)||{channels:[...rule.channels],prefix:rule.prefix||""};
        const details=this.el("details"),summary=this.el("summary","Customize delivery");details.append(summary);
        for(const channel of rule.available_channels){
          const label=this.el("label",undefined,"row"),check=this.el("input");check.type="checkbox";check.checked=draft.channels.includes(channel);check.disabled=!this._hass.user?.is_admin;
          check.onchange=()=>{draft.channels=check.checked?[...new Set([...draft.channels,channel])]:draft.channels.filter(c=>c!==channel);this._ruleDrafts.set(rule.id,draft);};
          const description=this.el("div",undefined,"grow");description.append(this.el("strong",names[channel]||channel),this.el("p",(targets[channel]||[]).join(", ")||"No configured target","muted small"));
          label.append(check,description);details.append(label);
        }
        const prefix=this.el("input");prefix.type="text";prefix.maxLength=120;prefix.value=draft.prefix;prefix.placeholder="Optional message prefix";prefix.style.cssText="width:100%;height:auto;padding:8px;box-sizing:border-box";prefix.disabled=!this._hass.user?.is_admin;
        prefix.oninput=()=>{draft.prefix=prefix.value;this._ruleDrafts.set(rule.id,draft);};
        details.append(this.el("p","Optional message prefix"),prefix);
        if(this._hass.user?.is_admin)details.append(this.button("Save changes",()=>this.ruleAction(rule,"customize",{channels:draft.channels,prefix:draft.prefix})));
        item.append(details);
      }
      if(this._hass.user?.is_admin){
        const controls=this.el("div",undefined,"row");
        if(rule.status==="deleted")controls.append(this.button("Reinstall defaults",()=>this.ruleAction(rule,"reinstall")));
        else{
          controls.append(this.button(rule.status==="active"?"Pause":"Resume",()=>{if(rule.status!=="active"||confirm("Pause this rule's phone, text, voice and light delivery? Persistent HA notices still work."))this.ruleAction(rule,rule.status==="active"?"pause":"resume");}));
          controls.append(this.button("Delete",()=>{if(confirm("Delete this rule's custom settings and stop its delivery? You can reinstall defaults later."))this.ruleAction(rule,"delete");}));
          controls.append(this.button("Reset defaults",()=>{if(confirm("Replace this rule's settings with defaults and enable it?"))this.ruleAction(rule,"reinstall");}));
        }
        item.append(controls);
      }
      card.append(item);
    }
    const link=this.el("a","Open Home Assistant Automations");link.href="/config/automation/dashboard";
    card.append(this.el("p","For advanced custom actions, create a native HA automation using event type leak_listener_alert. It runs independently of these built-in delivery rules.","muted small"),link);
  }
  info(row) {
    this.dispatchEvent(new CustomEvent("hass-more-info", {detail:{entityId:row.entity_id},bubbles:true,composed:true}));
  }
  format(ts) { return ts ? new Date(ts * 1000).toLocaleString() : "Not recorded"; }
  render() {
    if (!this.config || !this._hass) return;
    const root = this.shadowRoot;
    root.replaceChildren();
    const style = this.el("style");
    style.textContent = ":host{display:block}ha-card{padding:16px;box-sizing:border-box}h2{font-size:20px;margin:0 0 14px}h3{font-size:16px;margin:14px 0 8px}p{margin:6px 0}.muted{color:var(--secondary-text-color)}.row{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:8px 0}.grow{flex:1;min-width:120px}.item{border:1px solid var(--divider-color);border-radius:12px;padding:12px;margin:8px 0}.wet{border-color:var(--error-color,#db4437)}.good{color:var(--success-color,#43a047)}.warn{color:var(--warning-color,#f9a825)}.danger{color:var(--error-color,#db4437);font-weight:600}button,select{font:inherit;color:var(--primary-text-color);background:var(--secondary-background-color);border:1px solid var(--divider-color);border-radius:8px;padding:9px;cursor:pointer}button:focus-visible,select:focus-visible,input:focus-visible{outline:2px solid var(--primary-color)}button:hover{border-color:var(--primary-color)}input{width:20px;height:20px}progress{width:100%;height:12px;accent-color:var(--success-color,#43a047)}progress.low{accent-color:var(--error-color,#db4437)}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:8px}.small{font-size:13px}";
    style.textContent += ".thumb{width:100%;max-height:130px;object-fit:cover;border-radius:8px;display:block}.photo-button{padding:0;border:0;width:100%;background:none}.photo-box{margin:8px 0}details{margin:8px 0}summary{cursor:pointer;font-weight:500}";
    root.append(style);
    const card = this.el("ha-card");
    root.append(card);
    const status = this._hass.states["sensor.leak_listener_status"];
    if (!status || status.state === "unavailable" || !Array.isArray(status.attributes.sensors)) {
      card.append(this.el("h2","Leak Listener"),this.el("p","Monitoring service unavailable — do not assume sensors are dry.","danger"));
      return;
    }
    const a = status.attributes, rows = a.sensors, active = a.active_incidents || {};
    const view = this.config.view || "overview";
    const allActive = Object.entries(active);
    const health = rows.filter(r=>r.health);
    const shown = rows.filter(r=>!this._hidden.has(r.entity_id));
    const title = {overview:"Water leak protection",selection:"Sensor selection",batteries:"Water leak sensor batteries",settings:"Testing & monitoring",history:"Recent events",automations:"Alert automation manager",photos:"Sensor location photos"}[view];
    card.append(this.el("h2",title));
    if (view === "overview") {
      const summary = allActive.length ? allActive.length + " ACTIVE LEAK INCIDENT(S)" :
        !rows.length ? "NO SENSORS DISCOVERED" : rows.some(r=>!["on","off"].includes(r.state)) ? "Protection degraded" :
        health.length ? "No leaks detected · health warning" : "All monitored sensors dry";
      card.append(this.el("h3",summary,allActive.length||!rows.length?"danger":health.length||rows.some(r=>!["on","off"].includes(r.state))?"warn":"good"));
      card.append(this.el("p",rows.length+" monitored · "+shown.length+" selected for display · "+health.length+" health warning(s)","muted"));
      const disabled=(a.rules||[]).filter(r=>r.status!=="active");
      if(disabled.length)card.append(this.el("p",disabled.length+" alert rule(s) paused or deleted — check Automations.","warn"));
      for (const [eid,inc] of allActive) {
        const r = rows.find(x=>x.entity_id===eid);
        const box = this.el("div",undefined,"item wet");
        box.append(this.el("h3",(inc.test?"TEST — ":"")+inc.name+" · "+inc.area,"danger"));
        box.append(this.el("p",inc.missing?"Sensor removed — clearance not confirmed":r?.state==="on"?"Water detected":"Sensor unavailable — clearance not confirmed","danger"));
        box.append(this.el("p","Since "+this.format(inc.started)+(inc.acknowledged?" · Acknowledged":"")+(inc.lights_muted?" · Lights silenced":""),"small"));
        if(r)this.photo(r,box);
        const controls = this.el("div",undefined,"row");
        const data = {entity_id:eid,incident_id:inc.id};
        if (!inc.acknowledged) controls.append(this.button("Acknowledge",()=>this.command("acknowledge",data)),this.button("Snooze",()=>this.command("snooze",data)));
        if (!inc.lights_muted) controls.append(this.button("Silence lights only",()=>this.command("silence_lights",data)));
        if (inc.missing) controls.append(this.button("Retire removed sensor incident",()=>{if(confirm("Only retire after physically confirming the leak source is safe. This does not prove a dry sensor reading. Continue?"))this.command("retire_incident",data);}));
        box.append(controls); card.append(box);
      }
      if (health.length) {
        card.append(this.el("h3","Sensor health","warn"));
        for (const r of health) card.append(this.el("p",r.name+" — "+r.health,"warn"));
      }
      const grid=this.el("div",undefined,"grid");
      for (const r of shown) {
        const box=this.el("div",undefined,"item");
        box.append(this.el("strong",r.name),this.el("p",r.area,"muted small"),this.el("p",r.state==="on"?"WET":r.state==="off"?"Dry":"Unavailable",r.state==="on"?"danger":r.state==="off"?"good":"warn"));
        this.photo(r,box);
        box.append(this.el("p","Last sensor update: "+this.format(r.last_reported),"muted small"));
        box.append(this.button("Details",()=>this.info(r)));
        grid.append(box);
      }
      card.append(grid);
    } else if (view==="selection") {
      card.append(this.el("p","Display only. All discovered sensors remain monitored. New sensors are shown automatically; choices are saved on this browser/device.","muted"));
      const controls=this.el("div",undefined,"row");
      controls.append(this.button("Select all",()=>{this._hidden.clear();this.save();}),this.button("Deselect current",()=>{for(const r of rows)this._hidden.add(r.entity_id);this.save();}));
      const select=this.el("select");
      for(const area of ["All locations",...new Set(rows.map(r=>r.area))]) {
        const o=this.el("option",area);o.value=area==="All locations"?"":area;select.append(o);
      }
      select.value=this._filter;select.onchange=()=>{this._filter=select.value;this.render();};controls.append(select);
      card.append(controls);
      for(const r of rows.filter(r=>!this._filter||r.area===this._filter)) {
        const label=this.el("label",undefined,"row item");
        const input=this.el("input");input.type="checkbox";input.checked=!this._hidden.has(r.entity_id);
        input.onchange=()=>{input.checked?this._hidden.delete(r.entity_id):this._hidden.add(r.entity_id);this.save();};
        const txt=this.el("div",undefined,"grow");txt.append(this.el("strong",r.name),this.el("p",r.area,"muted small"));
        label.append(input,txt);card.append(label);
      }
      card.append(this.el("p",shown.length+" of "+rows.length+" displayed","muted"));
    } else if (view==="batteries") {
      card.append(this.el("p","All monitored sensors, lowest battery first","muted"));
      const batteries=rows.flatMap(r=>(r.batteries||[]).length?r.batteries.map(b=>({...b,name:r.name,area:r.area})):[{name:r.name,area:r.area,value:null}]).sort((x,y)=>(x.value??-1)-(y.value??-1));
      // Use the already-installed battery-state-card when available. Fallback below
      // remains usable without any third-party card and includes missing entities.
      const ctor=customElements.get("battery-state-card");
      if(ctor&&batteries.some(b=>b.entity_id)){
        try {
          const bc=document.createElement("battery-state-card");
          bc.setConfig({type:"custom:battery-state-card",secondary_info:"{last_changed}",collapse:50,colors:{steps:["#ff0000","#ffff00","#00ff00"],gradient:true},entities:batteries.filter(b=>b.entity_id).map(b=>({entity:b.entity_id,name:b.name}))});
          bc.hass=this._hass;card.append(bc);
          for(const b of batteries.filter(b=>!b.entity_id))card.append(this.el("p",b.name+" — no battery percentage entity","warn"));
          return;
        } catch (_) {}
      }
      for(const b of batteries){
        const box=this.el("div",undefined,"item"),r=this.el("div",undefined,"row");
        r.append(this.el("strong",b.name,"grow"),this.el("span",b.value===null?"Unknown":b.value+"%",b.value===null||b.value<a.battery_threshold?"warn":"good"));
        box.append(r);
        if(b.value!==null){const p=this.el("progress");p.max=100;p.value=b.value;if(b.value<a.battery_threshold)p.className="low";box.append(p);}
        card.append(box);
      }
    } else if (view==="settings") {
      card.append(this.el("p","Monitoring thresholds are shared across devices and retained after restart.","muted"));
      const fields={};
      for(const [key,label,min,max,step] of [["battery_threshold","Low battery (%)",0,100,1],["reminder_minutes","Reminder (minutes)",1,1440,1],["offline_minutes","Offline grace (minutes)",1,1440,1],["stale_hours","No sensor updates (hours; 0 disables)",0,720,1]]){
        const line=this.el("label",undefined,"row");
        const input=this.el("input");input.type="number";input.min=min;input.max=max;input.step=step;input.value=a[key];input.style.width="75px";input.style.height="auto";fields[key]=input;
        line.append(this.el("span",label,"grow"),input);card.append(line);
      }
      card.append(this.el("p","Sensor updates are routine reports such as battery, temperature or moisture readings. A long gap may suggest a dead battery or lost connection; cached readings are not proof of a live sensor.","muted small"));
      card.append(this.button("Save monitoring settings",()=>{const values={};for(const [key,input] of Object.entries(fields)){if(!input.checkValidity()||input.value===""){input.reportValidity();return;}values[key]=Number(input.value);}this.command("configure",values);}));

      card.append(this.button("Send TEST notification to enabled channels",()=>this.command("test_notification")));
      card.append(this.el("h3","Physical sensor tests"));
      card.append(this.el("p","Start a test on a dry sensor, wet its contacts briefly, then dry them. Alerts still fire and are marked TEST. Complete within 15 minutes.","muted"));
      for(const r of rows){
        const box=this.el("div",undefined,"item");
        box.append(this.el("strong",r.name),this.el("p","Last passed: "+this.format(r.last_test),"small muted"));
        if(r.test_pending){box.append(this.el("p","Test in progress","warn"),this.button("Cancel test",()=>this.command("cancel_test",{entity_id:r.entity_id})));}
        else if(r.state==="off"&&!r.incident){box.append(this.button("Start physical test",()=>this.command("start_test",{entity_id:r.entity_id})));}
        else box.append(this.el("p","Dry sensor required","warn"));
        card.append(box);
      }
    } else if(view==="automations"){
      this.rules(card,a);
    } else if(view==="photos"){
      card.append(this.el("p","Add a photo of each sensor in its actual location. Click any thumbnail to enlarge. Photos stay in your Home Assistant storage, not GitHub.","muted"));
      for(const r of rows){const item=this.el("div",undefined,"item");item.append(this.el("strong",r.name),this.el("p",r.area,"muted small"));this.photo(r,item,true);card.append(item);}
    } else if(view==="history"){
      for(const e of a.history||[]){
        const box=this.el("div",undefined,"item");
        box.append(this.el("strong",e.kind.replaceAll("_"," ")+" · "+e.name),this.el("p",this.format(e.timestamp)+" · "+e.area,"muted small"),this.el("p",e.detail||""));
        card.append(box);
      }
      if(!(a.history||[]).length)card.append(this.el("p","No events recorded yet.","muted"));
    }
  }
}
LeakListenerCard.photoCache=new Map();
if (!customElements.get("leak-listener-card")) customElements.define("leak-listener-card", LeakListenerCard);
window.customCards=window.customCards||[];
window.customCards.push({type:"leak-listener-card",name:"Leak Listener",description:"Dynamic leak monitoring and incident controls"});

/* Built-in sidebar panel: no Lovelace resource registration required. */
class LeakListenerPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode:"open"});
    this._cards=[];
    this._page="overview";
  }
  set hass(hass) {
    this._hass=hass;
    if(!this._ready)this.build();
    for(const card of this._cards)card.hass=hass;
  }
  set narrow(value){this._narrow=value;}
  set panel(value){this._panel=value;}
  set route(value){this._route=value;}
  build(){
    const root=this.shadowRoot;
    root.replaceChildren();
    const style=document.createElement("style");
    style.textContent=":host{display:block;height:100%;overflow:auto;background:var(--primary-background-color);color:var(--primary-text-color)}header{display:flex;gap:12px;align-items:center;position:sticky;top:0;z-index:2;padding:12px 16px;background:var(--app-header-background-color,var(--card-background-color));color:var(--app-header-text-color,var(--primary-text-color));box-shadow:0 1px 5px #0002}h1{font-size:20px;margin:0}nav{display:flex;gap:8px;flex-wrap:wrap;padding:14px 16px;max-width:1100px;margin:auto}button{font:inherit;color:var(--primary-text-color);background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:8px;padding:9px 13px;cursor:pointer}button[aria-current=true]{background:var(--primary-color);color:var(--text-primary-color,#fff)}.body{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,310px),1fr));gap:14px;max-width:1100px;margin:auto;padding:0 16px 24px;align-items:start}a{color:var(--primary-color)}";
    const header=document.createElement("header"),menu=document.createElement("button"),title=document.createElement("h1");
    menu.textContent="☰";menu.setAttribute("aria-label","Toggle sidebar");menu.onclick=()=>this.dispatchEvent(new CustomEvent("hass-toggle-menu",{bubbles:true,composed:true}));
    title.textContent="Leak Listener";header.append(menu,title);
    const nav=document.createElement("nav"),body=document.createElement("main");body.className="body";
    this._nav=nav;this._body=body;root.append(style,header,nav,body);this._ready=true;this.show(this._page);
  }
  show(page){
    this._page=page;
    this._nav.replaceChildren();this._body.replaceChildren();this._cards=[];
    for(const [id,label] of [["overview","Overview"],["selection","Sensor Selection"],["photos","Sensor Photos"],["automations","Automations"],["settings","Settings & History"]]){
      const b=document.createElement("button");b.textContent=label;b.setAttribute("aria-current",String(page===id));b.onclick=()=>this.show(id);this._nav.append(b);
    }
    const views=page==="overview"?["overview","batteries"]:page==="selection"?["selection"]:page==="photos"?["photos"]:page==="automations"?["automations"]:["settings","history"];
    for(const view of views){
      const card=document.createElement("leak-listener-card");card.setConfig({view});card.hass=this._hass;this._body.append(card);this._cards.push(card);
    }
    if(page==="settings"||page==="automations"){
      const box=document.createElement("ha-card");box.style.padding="16px";
      const h=document.createElement("h2");h.textContent="Notification channels";
      const p=document.createElement("p");p.textContent="Change phone, tablet, text, Alexa, and optional lights in the Leak Listener integration options. Persistent HA safety notices are always on. Individual rule delivery is managed in Automations.";
      const a=document.createElement("a");a.href="/config/integrations";a.textContent="Open Devices & Services → Leak Listener → Configure";
      box.append(h,p,a);this._body.append(box);
    }
  }
}
if(!customElements.get("leak-listener-panel"))customElements.define("leak-listener-panel",LeakListenerPanel);
