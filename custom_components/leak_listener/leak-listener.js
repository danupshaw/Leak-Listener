/* Leak Listener 1.2.0 UI. All text is inserted as textContent. */
const LL_VERSION="1.2.1";
const LL_PREFS="leak-listener-appearance";
const LL_TITLES={overview:"Water leak protection",selection:"Sensor selection",batteries:"Water leak sensor batteries",settings:"Monitoring settings",testing:"Sensor testing",history:"Long-term event history",recent:"Recent events",destinations:"Notification destinations",buttons:"Physical alarm buttons",timing:"Alarm timing",automations:"Alert automation manager",photos:"Sensor location photos"};
function llPreferences(){
  try{const p=JSON.parse(localStorage.getItem(LL_PREFS)||"{}");return {theme:["auto","aqua","slate"].includes(p.theme)?p.theme:"auto",density:p.density==="comfortable"?"comfortable":"compact"};}
  catch(_){return {theme:"auto",density:"compact"};}
}
function llName(name){
  return name.replace(/\s+Water Leak Sensor\b/gi,"").replace(/\s+Moisture\s*$/i,"").trim()||name;
}
class LeakListenerCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode: "open"});
    this._hidden = new Set();
    this._historyRows = [];
    this._historyTotal = 0;
    this._historyNext = null;
    this._historySnapshot = null;
    this._historyKind = "";
    this._historyLoaded = false;
    this._historyBusy = false;
    this._filter = "";
    this._sort = "name";
    this._ruleDrafts = new Map();
  }
  setConfig(config) { this.config = config; this.render(); }
  set hass(hass) {
    this._hass = hass;
    const status = hass.states["sensor.leak_listener_status"];
    this._hidden = new Set(status?.attributes?.hidden_sensors || []);
    const signature = JSON.stringify(status ? [status.state, status.attributes] : null);
    if (signature !== this._signature) {
      this._signature = signature;
      if (!this.shadowRoot.querySelector("dialog[open]") && !this.shadowRoot.activeElement?.matches("input,textarea,select")) this.render();
    }
  }
  getCardSize() { return 5; }
  async selection(operation, key) {
    try { await this.ws("leak_listener/selection/change", {operation,...(key?{key}:{})}); } catch (_) { this.render(); }
  }
  connectedCallback() {
    if(this.config?.view==="history" && !this._historyLoaded && !this._historyBusy) this.loadHistory(true);
  }
  disconnectedCallback() { if(this._photoDialog) this._photoDialog.close(); }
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
  openBatterySnooze(sensor,value) {
    const dialog=this.el("dialog",undefined,"battery-dialog");dialog.setAttribute("aria-label","Snooze battery warning");
    const prior=sensor.battery_snooze||{},duration=this.el("input"),level=this.el("input");
    let mode=value===null?"time":prior.level!=null?(prior.until!=null?"either":"level"):"level";
    duration.type="number";duration.min="1";duration.max="365";duration.step="1";duration.value=prior.until?Math.min(365,Math.max(1,Math.ceil((prior.until-Date.now()/1000)/86400))):7;
    level.type="number";level.min="0";level.max=String(Math.max(0,Math.ceil(value??0)-1));level.step="1";level.value=prior.level??Math.min(10,Number(level.max));
    const timeRow=this.el("label","Duration (days)","snooze-field"),levelRow=this.el("label","Notify again at (%)","snooze-field");timeRow.append(duration);levelRow.append(level);
    const segments=this.el("div",undefined,"segments");segments.setAttribute("role","group");segments.setAttribute("aria-label","Snooze condition");
    const choices=[];
    const refresh=()=>{timeRow.hidden=mode==="level";levelRow.hidden=mode==="time";for(const [id,b] of choices)b.setAttribute("aria-pressed",String(mode===id));};
    for(const [id,label] of [["time","Duration"],["level","Battery level"],["either","Either"]]){
      const b=this.button(label,()=>{mode=id;refresh();});b.disabled=id!=="time"&&(value===null||value<=0);choices.push([id,b]);segments.append(b);
    }
    if(value!==null&&value<=0)mode="time";
    refresh();
    const heading=this.el("div",undefined,"snooze-heading");const close=this.button("×",()=>dialog.close());close.setAttribute("aria-label","Close snooze dialog");heading.append(this.el("h2","Snooze battery warning"),close);
    const sensorLine=this.el("div",undefined,"battery-name");sensorLine.append(this.el("span",sensor.name),this.el("strong",value===null?"Unknown":value+"%","warn"));
    const threshold=this._hass.states["sensor.leak_listener_status"]?.attributes?.critical_battery_threshold;
    const note=threshold>0?"Critical override active at "+threshold+"%.":"Critical battery override is disabled.";
    dialog.append(heading,sensorLine,segments,timeRow,levelRow,this.el("p",note+" Water leak and offline warnings stay active.","muted small"));
    const buttons=this.el("div",undefined,"dialog-actions");
    const save=this.button("Save snooze",async()=>{const data={key:sensor.photo_key,operation:"snooze"};if(mode!=="level"){if(!duration.value||!duration.reportValidity())return;data.minutes=Number(duration.value)*1440;}if(mode!=="time"){if(!level.value||!level.reportValidity())return;data.level=Number(level.value);}save.disabled=true;try{await this.ws("leak_listener/battery/snooze",data);dialog.close();}catch(_){}finally{save.disabled=false;}});
    save.className="primary-action";buttons.append(this.button("Cancel",()=>dialog.close()),save);dialog.append(buttons);
    dialog.addEventListener("close",()=>{dialog.remove();this.render();},{once:true});this.shadowRoot.append(dialog);dialog.showModal();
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
    if(this._photoDialog?.open) this._photoDialog.close();
    const dialog=this.el("dialog");
    dialog.setAttribute("aria-label",row.name+" location photo");
    dialog.style.cssText="width:min(92vw,920px);max-width:92vw;max-height:90dvh;overflow:auto;box-sizing:border-box;border:0;border-radius:12px;padding:14px;background:var(--card-background-color,#fff);color:var(--primary-text-color);";
    const bar=this.el("div",undefined,"photo-modal-bar");
    const heading=this.el("h3",row.name+" · "+row.area,"grow");
    const close=this.button("×",()=>dialog.close());close.className="modal-close";close.setAttribute("aria-label","Close photo");close.title="Close photo";
    bar.append(heading,close);
    const image=this.el("img");image.src=src;image.alt=row.name+" location photo";image.style.cssText="display:block;width:auto;height:auto;max-width:100%;max-height:calc(82dvh - 70px);object-fit:contain;margin:8px auto;";
    dialog.append(bar,image);
    dialog.addEventListener("click",event=>{
      if(event.target!==dialog)return;
      const r=dialog.getBoundingClientRect();
      if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)dialog.close();
    });
    dialog.addEventListener("cancel",event=>{event.preventDefault();dialog.close();});
    this._photoDialog=dialog;this.shadowRoot.append(dialog);
    dialog.addEventListener("close",()=>{dialog.remove();this._photoDialog=null;this.render();},{once:true});
    dialog.showModal();close.focus();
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
  mdi(name,color) { const icon=this.el("ha-icon");icon.setAttribute("icon",name);icon.className="rule-icon";if(color)icon.style.color=color;return icon; }
  async incidentAction(service,data) {
    await this.command(service,data);
  }
  incidentControls(inc,eid) {
    const controls=this.el("div",undefined,"row");
    const data={entity_id:eid,incident_id:inc.id};
    const snoozed=(inc.snooze_until||0)>Date.now()/1000;
    if(!inc.acknowledged){
      controls.append(this.button("Acknowledge — stop reminders",()=>this.incidentAction("acknowledge",data)));
      const select=this.el("select");select.setAttribute("aria-label","Snooze duration");
      const preferred=this._hass.states["sensor.leak_listener_status"]?.attributes?.snooze_minutes||15;
      for(const m of [...new Set([5,10,15,30,60,120,preferred])].sort((x,y)=>x-y)){const o=this.el("option",m+" min");o.value=String(m);select.append(o);}
      select.value=String(preferred);const snoozeRow=this.el("div",undefined,"compact-controls");snoozeRow.append(select,this.button(snoozed?"Extend snooze":"Snooze alarm",()=>this.incidentAction("snooze",{...data,minutes:Number(select.value)})));controls.append(snoozeRow);
    }
    if(inc.acknowledged||snoozed)controls.append(this.button("Resume reminders",()=>this.incidentAction("resume_incident",data)));
    if(!inc.lights_muted)controls.append(this.button("Silence lights only",()=>this.incidentAction("silence_lights",data)));
    if(snoozed)controls.append(this.el("p","Snoozed until "+this.format(inc.snooze_until),"warn small"));
    return controls;
  }
  async loadHistory(reset=false) {
    if(this._historyBusy||!this._hass)return;
    if(!reset&&this._historyNext===null)return;
    this._historyBusy=true;
    try{
      const data={type:"leak_listener/history/page",limit:100,...(this._historyKind?{kind:this._historyKind}:{})};
      if(!reset){data.before=this._historyNext;data.snapshot=this._historySnapshot;}
      const result=await this._hass.callWS(data);
      this._historyRows=reset?result.rows:[...this._historyRows,...result.rows];
      this._historyTotal=result.total;this._historyNext=result.next_before;this._historySnapshot=result.snapshot;
      this._historyLoaded=true;this._historyError="";
    }catch(err){this._historyError=err.message||String(err);}
    finally{this._historyBusy=false;if(this.isConnected)this.render();}
  }
  async exportHistory(format) {
    if(this._exportBusy)return;
    this._exportBusy=true;this.render();
    try{
      let before=null,snapshot=null,rows=[];
      do {
        const req={type:"leak_listener/history/page",limit:1000};
        if(before!==null){req.before=before;req.snapshot=snapshot;}
        const page=await this._hass.callWS(req);
        rows.push(...page.rows);snapshot=page.snapshot;before=page.next_before;
      }while(before!==null);
      const columns=["timestamp","kind","entity_id","name","area","detail"];
      const clean=v=>{let str=String(v??"");if(/^[=+@\-\t\r\n]/.test(str))str="'"+str;return '"'+str.replaceAll('"','""')+'"';};
      const output=format==="json"?JSON.stringify(rows,null,2):columns.join(",")+"\r\n"+rows.map(row=>columns.map(k=>clean(k==="timestamp"?new Date(row[k]*1000).toISOString():row[k])).join(",")).join("\r\n");
      const blob=new Blob([output],{type:format==="json"?"application/json":"text/csv;charset=utf-8"});
      const url=URL.createObjectURL(blob),link=this.el("a");link.href=url;link.download="leak-listener-history-"+new Date().toISOString().slice(0,10)+"."+format;
      document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
    }catch(err){alert("History export failed: "+(err.message||err));}finally{this._exportBusy=false;this.render();}
  }
  async loadButtons(){
    if(this._buttonLoading)return;
    this._buttonLoading=true;this._buttonError="";
    try{this._buttonChoices=await this._hass.callWS({type:"leak_listener/buttons/list"});}
    catch(err){this._buttonError=err.message||String(err);}
    finally{this._buttonLoading=false;if(this.isConnected)this.render();}
  }
  buttons(card,a) {
    card.append(this.el("p","Choose any supported physical button, including Zigbee2MQTT device triggers and event entities. Assignments are added to Leak Listener; they do not replace existing automations or claim exclusive use of a button.","muted"));
    if(!this._hass.user?.is_admin){card.append(this.el("p","An administrator can change these shared settings.","muted"));return;}
    const cfg=a.button_controls||{};
    if(!this._buttonDraft)this._buttonDraft={...cfg};
    const draft=this._buttonDraft,fields={};
    if(!this._buttonChoices&&!this._buttonLoading&&!this._buttonError)this.loadButtons();
    const fallback=Object.values(this._hass.states).filter(s=>s.entity_id.startsWith("event.")&&Array.isArray(s.attributes.event_types)).map(s=>({id:s.entity_id,label:(s.attributes.friendly_name||s.entity_id)+" (event entity)",presses:s.attributes.event_types.map(t=>({id:t,label:t.replaceAll("_"," ")}))}));
    const candidates=this._buttonChoices||fallback;
    card.append(this.el("p",this._buttonLoading?"Finding available button presses…":candidates.length+" button sources available. Includes buttons already used elsewhere.","muted small"),this.button("Refresh button list",()=>this.loadButtons()));
    if(this._buttonError)card.append(this.el("p","Device trigger discovery failed: "+this._buttonError+". Event entities are still available; retry refresh.","warn small"));
    for(const error of a.button_binding_errors||[])card.append(this.el("p",error,"warn"));
    for(const [role,title] of [["snooze","Snooze current alarms"],["ack","Acknowledge current alarms (stop repeats)"]]){
      const item=this.el("div",undefined,"item");item.append(this.el("h3",title));
      const entity=this.el("select"),event=this.el("select");entity.setAttribute("aria-label",title+" button");event.setAttribute("aria-label",title+" press");
      const empty=this.el("option","Not assigned");empty.value="";entity.append(empty);
      for(const source of candidates){const o=this.el("option",source.label);o.value=source.id;entity.append(o);}
      if(draft[role+"_entity"]&&!candidates.some(s=>s.id===draft[role+"_entity"])){const o=this.el("option",draft[role+"_entity"]+" (not currently discovered)");o.value=draft[role+"_entity"];entity.append(o);}
      entity.value=draft[role+"_entity"]||"";
      const fill=(saved)=>{event.replaceChildren();const blank=this.el("option","Choose press type");blank.value="";event.append(blank);const source=candidates.find(s=>s.id===entity.value);for(const press of source?.presses||[]){const o=this.el("option",press.label);o.value=press.id;event.append(o);}if(saved&&!source?.presses?.some(p=>p.id===saved)){const o=this.el("option","Previously assigned press (not discovered)");o.value=saved;event.append(o);}event.value=saved||"";event.disabled=!entity.value;};
      fill(draft[role+"_event"]);
      entity.onchange=()=>{draft[role+"_entity"]=entity.value;draft[role+"_event"]="";fill("");};
      event.onchange=()=>{draft[role+"_event"]=event.value;};
      fields[role]={entity,event};const group=this.el("div",undefined,"button-fields");
      const first=this.el("label","Button source","field-label");first.append(entity);
      const second=this.el("label","Press type","field-label");second.append(event);
      group.append(first,second);item.append(group);card.append(item);
    }
    const mins=this.el("input");mins.type="number";mins.min="1";mins.max="1440";mins.value=draft.minutes||15;mins.style.cssText="width:80px;height:auto";mins.oninput=()=>{draft.minutes=mins.value;};const label=this.el("label","Physical button snooze (minutes): ","compact-label");label.append(mins);card.append(label);
    card.append(this.button("Save physical button settings",async()=>{if(!mins.checkValidity()||!mins.value)return;for(const role of ["snooze","ack"]){if(Boolean(fields[role].entity.value)!==Boolean(fields[role].event.value)){alert("Select both a button and press type, or leave both unassigned.");return;}}try{const result=await this.ws("leak_listener/buttons/configure",{snooze_entity:fields.snooze.entity.value,snooze_event:fields.snooze.event.value,ack_entity:fields.ack.entity.value,ack_event:fields.ack.event.value,minutes:Number(mins.value)});this._buttonDraft=null;alert(result?.errors?.length?"Saved with binding errors: "+result.errors.join("; "):"Physical button settings saved. Test the selected presses during a marked leak test.");}catch(_){}}));
    card.append(this.el("p","If a Zigbee2MQTT press is missing, press it once, then refresh this list. For devices without a supported press trigger, use a native HA automation with the Leak Listener: Control active alarms action. Choose snooze or acknowledge. Avoid reusing an important existing button action.","muted small"));
    const link=this.el("a","Open Home Assistant Automations");link.href="/config/automation/dashboard";card.append(link);
  }
  alarmTiming(card,a) {
    card.append(this.el("p","Reminder interval controls how often an unacknowledged wet incident repeats. Alarm snooze temporarily delays that incident’s reminders. Neither setting pauses a delivery rule or marks a sensor dry.","muted small"));
    const fields={};
    for(const [key,label,value] of [["reminder_minutes","Repeat leak reminders every (minutes)",a.reminder_minutes],["snooze_minutes","Default alarm snooze (minutes)",a.snooze_minutes||15]]){
      const row=this.el("label",undefined,"row timing-field");const input=this.el("input");input.type="number";input.min="1";input.max="1440";input.step="1";input.value=value;input.style.cssText="width:76px;height:auto";input.disabled=!this._hass.user?.is_admin;fields[key]=input;row.append(this.el("span",label),input);card.append(row);
    }
    if(this._hass.user?.is_admin)card.append(this.button("Save alarm timing",()=>{const values={};for(const [key,input] of Object.entries(fields)){if(!input.value||!input.checkValidity()){input.reportValidity();return;}values[key]=Number(input.value);}this.command("configure",values);}));
    card.append(this.el("p","The default snooze is preselected in incident controls and used by phone/tablet notification actions. Physical buttons have their own snooze duration in Settings & History.","muted small"));
    if(!Object.keys(a.active_incidents||{}).length)card.append(this.el("p","No active leak alarms. Acknowledge and Snooze will appear on Overview and Automations when water is detected.","muted small"));
  }
  recent(card,a) {
    const rows=(a.history||[]).slice(0,8);
    card.append(this.el("p","Latest eight events. Open Long-term History for the complete archive and exports.","muted small"));
    for(const e of rows){const box=this.el("div",undefined,"item");box.append(this.el("strong",e.kind.replaceAll("_"," ")+" · "+e.name),this.el("p",this.format(e.timestamp)+" · "+e.area,"muted small"),this.el("p",e.detail||""));card.append(box);}
    if(!rows.length)card.append(this.el("p","No recent events.","muted"));
  }
  destinations(card,a) {
    const heading=card.querySelector("h2");if(heading){heading.prepend(this.mdi("mdi:cog-outline"));heading.classList.add("dest-heading");}
    const t=a.notification_targets||{};
    const groups=[["mdi:cellphone","Phones and tablets",[...(t.phone||[]),...(t.tablet||[])]],["mdi:message-text-outline","Backup text services",t.text||[]],["mdi:speaker","Alexa speakers",t.voice||[]],["mdi:lightbulb-outline","Flashing lights",t.lights||[]]];
    for(const [icon,label,values] of groups){const row=this.el("div",undefined,"dest-row");row.append(this.mdi(icon));const content=this.el("div",undefined,"grow");content.append(this.el("strong",label),this.el("p",[...new Set(values)].join(", ")||"Not configured or disabled","muted small"));row.append(content);card.append(row);}
    const entry=a.entry_id;
    const link=this.el("a","Open Leak Listener → Configure delivery destinations and lights");link.className="dest-link";link.href="/config/integrations/integration/leak_listener"+(entry?"#config_entry="+encodeURIComponent(entry):"");
    if(this._hass.user?.is_admin)card.append(link);
    card.append(this.el("p","Choose Configure in the Leak Listener integration entry to change delivery destinations. Use Automations to choose which types of alerts use those destinations.","muted small"));
  }
  history(card,a) {
    card.append(this.el("p","Long-term local event archive. Export includes all stored events, not only those on screen.","muted"));
    const controls=this.el("div",undefined,"row"),filter=this.el("select");filter.setAttribute("aria-label","Filter history");
    for(const [value,label] of [["","All events"],["leak","New leaks"],["dry","Resolved leaks"],["reminder","Reminders"],["health","Sensor health"],["acknowledge","Acknowledgments"],["snooze","Snoozes"],["test_passed","Physical tests"]]){const o=this.el("option",label);o.value=value;filter.append(o);}
    filter.value=this._historyKind;filter.onchange=()=>{this._historyKind=filter.value;this.loadHistory(true);};
    controls.append(filter,this.button("Refresh",()=>this.loadHistory(true)),this.button(this._exportBusy?"Exporting…":"Export CSV",()=>this.exportHistory("csv")),this.button("Export JSON",()=>this.exportHistory("json")));card.append(controls);
    if(this._historyError)card.append(this.el("p","Archive unavailable: "+this._historyError+"; showing recent events.","warn"));
    const rows=this._historyLoaded?this._historyRows:(a.history||[]);
    card.append(this.el("p",this._historyLoaded?rows.length+" of "+this._historyTotal+" matching events":"Recent events","muted small"));
    for(const e of rows){const box=this.el("div",undefined,"item");box.append(this.el("strong",e.kind.replaceAll("_"," ")+" · "+e.name),this.el("p",this.format(e.timestamp)+" · "+e.area,"muted small"),this.el("p",e.detail||""));card.append(box);}
    if(!rows.length)card.append(this.el("p","No matching events.","muted"));
    if(this._historyNext!==null)card.append(this.button("Load more",()=>this.loadHistory()));
  }
  rules(card,a){
    card.append(this.el("p","These are Leak Listener's built-in alert automations, not separate Home Assistant automation entities. Monitoring and persistent HA safety notices remain active even when a delivery rule is paused or deleted.","muted"));
    const names={phone:"Critical phone push",tablet:"Tablet push",text:"Backup text",voice:"Alexa announcements",lights:"Short light flashes"};
    const rules=a.rules||[],targets=a.notification_targets||{};
    if(!rules.length){card.append(this.el("p","Automation controls unavailable. Update/restart the integration.","warn"));return;}
    const current=Object.entries(a.active_incidents||{});
    if(current.length){
      const alarms=this.el("div",undefined,"item wet");alarms.append(this.el("h3","Active leak alarms","danger"),this.el("p","Acknowledge stops repeated alarms for that incident; snooze only delays them. The sensor remains monitored.","muted small"));
      for(const [eid,inc] of current){const item=this.el("div",undefined,"item");item.append(this.el("strong",inc.name+" · "+inc.area),this.incidentControls(inc,eid));alarms.append(item);}
      card.append(alarms);
    }else card.append(this.el("p","No active leak alarms to acknowledge. When a sensor reports water, Acknowledge and Snooze appear here and on Overview. You can also use your phone notification actions.","muted small"));
    const grid=this.el("div",undefined,"rule-grid");
    const icons={leak:"mdi:water-alert",reminder:"mdi:timer-alert-outline",restart:"mdi:restart",dry:"mdi:check-circle-outline",health:"mdi:battery-alert",health_clear:"mdi:heart-pulse",removed:"mdi:radar",retired:"mdi:archive-check-outline",watchdog:"mdi:shield-check-outline",test:"mdi:bell-ring-outline"};
    const colors={leak:"#318ac9",reminder:"#dc963c",restart:"#318ac9",dry:"#41956c",health:"#dc963c",health_clear:"#41956c",removed:"#318ac9",retired:"#78909c",watchdog:"#318ac9",test:"#8b75bf"};
    for(const rule of rules){
      const item=this.el("div",undefined,"item rule-card");
      const snoozed=rule.snoozed??((rule.snooze_until||0)>Date.now()/1000);
      const line=this.el("div",undefined,"row");
      line.append(this.mdi(icons[rule.id]||"mdi:cog",colors[rule.id]),this.el("strong",rule.label,"grow rule-title"),this.el("span",snoozed?"Snoozed":rule.status==="active"?"Enabled":rule.status==="paused"?"Paused":"Deleted",rule.status==="active"&&!snoozed?"good":"warn"));
      if(snoozed)item.append(this.el("p","Delivery snoozed until "+this.format(rule.snooze_until),"warn small"));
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
          if(rule.status==="active"){
            if(snoozed)controls.append(this.button("End snooze",()=>this.ruleAction(rule,"resume")));
            else {
              const timed=this.el("details"), summary=this.el("summary","Temporarily pause this automation");
              timed.append(summary,this.el("p","This pauses this automation's external notifications for ALL incidents. It does not change the leak reminder interval or acknowledge an incident.","muted small"));
              const label=this.el("label","Pause for: "),select=this.el("select");select.setAttribute("aria-label","Temporary pause duration");label.className="compact-label";
              for(const m of [5,15,30,60,120]){const o=this.el("option",m+" minutes");o.value=String(m);select.append(o);}select.value="15";
              label.append(select);const group=this.el("div",undefined,"compact-controls");group.append(label,this.button("Start timed pause",()=>{if(confirm("Pause this automation for "+select.value+" minutes for ALL incidents? Persistent HA safety notices remain active."))this.ruleAction(rule,"snooze",{minutes:Number(select.value)});}));timed.append(group);
              item.append(timed);
            }
          }
          controls.append(this.button("Test automation",async()=>{if(!confirm("Send a clearly labeled TEST through this automation’s saved destinations? This does not simulate a real leak."))return;const lights=rule.channels.includes("lights")&&(targets.lights||[]).length>0&&confirm("Also test the configured lights with a brief flash?");try{const result=await this.ws("leak_listener/rule/test",{rule:rule.id,test_lights:Boolean(lights)});alert("TEST service results (not receipt confirmation):\n"+result.map(r=>(r.accepted?"Accepted: ":"Failed: ")+r.destination).join("\n"));}catch(_){}}));
          controls.append(this.button("Delete",()=>{if(confirm("Delete this rule's custom settings and stop its delivery? You can reinstall defaults later."))this.ruleAction(rule,"delete");}));
          controls.append(this.button("Reset defaults",()=>{if(confirm("Replace this rule's settings with defaults and enable it?"))this.ruleAction(rule,"reinstall");}));
        }
        item.append(controls);
      }
      grid.append(item);
    }
    card.append(grid);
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
    style.textContent += ".thumb{width:100%;height:130px;object-fit:contain;border-radius:8px;display:block;background:var(--secondary-background-color)}.photo-button{padding:0;border:0;width:min(100%,220px);background:none}.photo-box{margin:8px 0}.photo-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:12px}.rule-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,285px),1fr));gap:12px;align-items:start}.rule-card{margin:0}.rule-title{font-size:18px;line-height:1.25;min-width:110px}.rule-icon{color:var(--primary-color);--mdc-icon-size:26px;flex:none}.photo-modal-bar{position:sticky;top:0;display:flex;align-items:center;justify-content:space-between;gap:10px;background:var(--card-background-color,#fff);z-index:2}.photo-modal-bar h3{margin:0}.modal-close{font-size:26px;line-height:1;width:42px;height:42px;padding:0;flex:none}dialog::backdrop{background:#000b}details{margin:8px 0}summary{cursor:pointer;font-weight:500}";
    style.textContent+=".compact-controls{display:flex;align-items:center;flex-wrap:wrap;gap:9px;margin:8px 0 4px}.compact-label{display:inline-flex;align-items:center;flex-wrap:wrap;gap:8px}.compact-controls select,.compact-controls button,.button-fields select{padding:6px 8px;max-width:100%;min-height:34px;box-sizing:border-box}.button-fields{display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr))}.field-label{display:flex;flex-direction:column;gap:5px;min-width:0;font-size:13px;color:var(--secondary-text-color)}.field-label select{width:100%;min-width:0;color:var(--primary-text-color);font-size:14px}.dest-heading{display:flex;align-items:center;gap:10px}.dest-heading .rule-icon,.dest-row .rule-icon{color:var(--secondary-text-color)}.dest-row{display:flex;align-items:center;gap:14px;padding:8px 0}.dest-row strong{font-size:16px;font-weight:500}.dest-row p{margin:3px 0}.dest-link{display:block;text-align:center;text-decoration:none;font-weight:600;color:var(--primary-text-color);border:1px solid var(--divider-color);border-radius:10px;padding:14px;margin:12px 0}.dest-link:hover{border-color:var(--primary-color)}";
    style.textContent+=".timing-field{justify-content:flex-start;gap:10px}.timing-field span{min-width:0}.timing-field input{flex:none;max-width:100%;box-sizing:border-box}";
    style.textContent += `
:host{min-width:0;line-height:1.4;font-size:14px;overflow-wrap:anywhere}
ha-card.ll-card{padding:var(--ll-card-pad,12px);border:1px solid var(--divider-color);border-radius:12px;box-shadow:none;background:var(--ll-section-surface,var(--card-background-color));color:var(--primary-text-color)}
.section-card{border:0!important;border-radius:0!important}.section-card>h2:first-child{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
h2{font-size:17px;margin:0 0 10px;font-weight:650}h3{font-size:15px;margin:12px 0 6px}p{margin:4px 0}.row{gap:8px;margin:5px 0}.grow{min-width:0}.item{padding:var(--ll-item-pad,8px);margin:var(--ll-item-margin,5px) 0;border-radius:9px;min-width:0;background:var(--ll-item-surface,var(--card-background-color));border-color:var(--ll-item-border,var(--divider-color))}.item.wet{border-color:var(--error-color,#db4437)}.grid{grid-template-columns:repeat(auto-fit,minmax(min(100%,175px),1fr));align-items:start}.sensor-grid .item{margin:0}.sensor-tile .thumb{height:var(--ll-thumb,76px)}.sensor-tile .photo-box:empty{display:none}.sensor-tile button:not(.photo-button){min-height:36px}
button,select{max-width:100%;box-sizing:border-box;font-size:13px;padding:6px 10px;min-height:36px}button:disabled{opacity:.5;cursor:default}input[type=number]{font:inherit;box-sizing:border-box;min-height:36px;max-width:100%;background:var(--secondary-background-color);color:var(--primary-text-color);border:1px solid var(--divider-color);border-radius:6px;padding:5px 7px}input[type=file][hidden]{display:none}
.battery-entry{padding:var(--ll-battery-pad,7px) 8px;background:var(--ll-item-surface,var(--card-background-color));border-bottom:1px solid var(--ll-item-border,var(--divider-color))}.battery-entry:first-of-type{border-radius:7px 7px 0 0}.battery-entry:last-child{border:0;border-radius:0 0 7px 7px}.battery-name{display:flex;align-items:baseline;justify-content:space-between;gap:8px;line-height:1.35}.battery-name>strong,.battery-name>span{min-width:0}.battery-name>span:last-child,.battery-name>strong:last-child{flex:none;font-variant-numeric:tabular-nums}.battery-name>strong{font-weight:550}.battery-entry progress{display:block;appearance:none;-webkit-appearance:none;border:0;border-radius:99px;overflow:hidden;background:var(--divider-color);height:var(--ll-gauge,5px);margin:5px 0 2px;color:var(--success-color);accent-color:var(--success-color)}.battery-entry progress::-webkit-progress-bar{background:var(--divider-color)}.battery-entry progress::-webkit-progress-value{background:currentColor;border-radius:99px}.battery-entry progress::-moz-progress-bar{background:currentColor;border-radius:99px}.battery-entry progress.low{color:var(--warning-color);accent-color:var(--warning-color)}.battery-entry progress.critical{color:var(--error-color);accent-color:var(--error-color)}.battery-actions{display:flex;flex-wrap:wrap;gap:5px;margin-top:3px}.battery-actions button{background:transparent;color:var(--primary-color);border:0;padding:3px 9px;min-height:36px}.battery-entry p{margin:4px 0 0}
.battery-dialog{box-sizing:border-box;width:min(400px,calc(100% - 24px));max-width:calc(100% - 24px);max-height:calc(100dvh - 32px);overflow:auto;padding:14px;border:1px solid var(--divider-color);border-radius:12px;background:var(--card-background-color);color:var(--primary-text-color);margin:auto}.snooze-heading{display:flex;align-items:center;justify-content:space-between;gap:8px}.snooze-heading h2{margin:0}.snooze-heading button{background:transparent;border:0;font-size:22px;line-height:1;min-width:36px}.segments{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:3px;margin:12px 0 8px;padding:3px;background:var(--secondary-background-color);border-radius:8px}.segments button{background:transparent;border:0;padding:5px 3px;min-height:40px;font-size:12px}.segments button[aria-pressed=true],.primary-action{background:var(--primary-color);color:var(--text-primary-color,#fff);border-color:var(--primary-color)}.snooze-field{display:flex;justify-content:space-between;align-items:center;gap:8px;margin:7px 0}.snooze-field[hidden]{display:none}.snooze-field input{width:76px;flex:none}.dialog-actions{display:flex;justify-content:flex-end;gap:8px;margin-top:12px}.dialog-actions button{min-height:40px}
@media(pointer:coarse){button,select,.battery-actions button,.segments button,.dialog-actions button{min-height:44px}input[type=number]{min-height:44px}.photo-button{min-height:0}}
@media(max-width:560px){.grid.sensor-grid{grid-template-columns:1fr}.sensor-tile .photo-button{width:min(100%,150px)}.dest-row{gap:8px}.dest-row strong{font-size:14px}.row .grow{flex-basis:100px}.rule-title{font-size:15px}}
`;
    root.append(style);
    const card = this.el("ha-card");card.classList.add("ll-card");if(this.config.section)card.classList.add("section-card");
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
    const shown = rows.filter(r=>!this._hidden.has(r.photo_key));
    const title = LL_TITLES[view];
    card.append(this.el("h2",title));
    if (view === "overview") {
      const summary = allActive.length ? allActive.length + " ACTIVE LEAK INCIDENT(S)" :
        !rows.length ? "NO SENSORS DISCOVERED" : rows.some(r=>!["on","off"].includes(r.state)) ? "Protection degraded" :
        health.length ? "No leaks detected · health warning" : "All monitored sensors dry";
      card.append(this.el("h3",summary,allActive.length||!rows.length?"danger":health.length||rows.some(r=>!["on","off"].includes(r.state))?"warn":"good"));
      card.append(this.el("p",rows.length+" monitored · "+shown.length+" selected for display · "+health.length+" health warning(s)","muted"));
      const disabled=(a.rules||[]).filter(r=>r.status!=="active"||(r.snooze_until||0)>Date.now()/1000);
      if(disabled.length)card.append(this.el("p",disabled.length+" alert rule(s) paused, snoozed or deleted — check Automations.","warn"));
      if(allActive.length)card.append(this.el("p","Acknowledge an incident below to stop its repeated alarms. Snooze temporarily; neither action marks a wet sensor dry.","muted"));
      else card.append(this.el("p","No active alarms. Acknowledge and Snooze appear here when a sensor detects water. Alarm timing is in Automations or Settings & History.","muted small"));
      for (const [eid,inc] of allActive) {
        const r = rows.find(x=>x.entity_id===eid);
        const box = this.el("div",undefined,"item wet");
        box.append(this.el("h3",(inc.test?"TEST — ":"")+inc.name+" · "+inc.area,"danger"));
        box.append(this.el("p",inc.missing?"Sensor removed — clearance not confirmed":r?.state==="on"?"Water detected":"Sensor unavailable — clearance not confirmed","danger"));
        box.append(this.el("p","Since "+this.format(inc.started)+(inc.acknowledged?" · Acknowledged":"")+(inc.lights_muted?" · Lights silenced":""),"small"));
        if(r)this.photo(r,box);
        const controls = this.incidentControls(inc,eid);
        const data = {entity_id:eid,incident_id:inc.id};
        if (inc.missing) controls.append(this.button("Retire removed sensor incident",()=>{if(confirm("Only retire after physically confirming the leak source is safe. This does not prove a dry sensor reading. Continue?"))this.command("retire_incident",data);}));
        box.append(controls); card.append(box);
      }
      if (health.length) {
        card.append(this.el("h3","Sensor health","warn"));
        for (const r of health) card.append(this.el("p",r.name+" — "+r.health+(r.battery_snooze?" (battery warning snoozed)":""),r.battery_warning==="critical"?"danger":"warn"));
      }
      const grid=this.el("div",undefined,"grid sensor-grid");
      for (const r of shown) {
        const box=this.el("div",undefined,"item sensor-tile");
        box.append(this.el("strong",r.name),this.el("p",r.area,"muted small"),this.el("p",r.state==="on"?"WET":r.state==="off"?"Dry":"Unavailable",r.state==="on"?"danger":r.state==="off"?"good":"warn"));
        this.photo(r,box);
        box.append(this.el("p","Last sensor update: "+this.format(r.last_reported),"muted small"));
        box.append(this.button("Details",()=>this.info(r)));
        grid.append(box);
      }
      card.append(grid);
    } else if (view==="selection") {
      card.append(this.el("p","Display only. All discovered sensors remain monitored. New sensors are shown automatically. Selections are shared across all HA users and devices; administrators can change them.","muted"));
      const controls=this.el("div",undefined,"row");
      if(this._hass.user?.is_admin)controls.append(this.button("Select all",()=>this.selection("all")),this.button("Deselect current",()=>this.selection("none")));
      const select=this.el("select");
      for(const area of ["All locations",...new Set(rows.map(r=>r.area))]) {
        const o=this.el("option",area);o.value=area==="All locations"?"":area;select.append(o);
      }
      select.value=this._filter;select.onchange=()=>{this._filter=select.value;this.render();};controls.append(select);
      card.append(controls);
      for(const r of rows.filter(r=>!this._filter||r.area===this._filter)) {
        const label=this.el("label",undefined,"row item");
        const input=this.el("input");input.type="checkbox";input.checked=!this._hidden.has(r.photo_key);input.disabled=!this._hass.user?.is_admin;
        input.onchange=()=>this.selection(input.checked?"show":"hide",r.photo_key);
        const txt=this.el("div",undefined,"grow");txt.append(this.el("strong",r.name),this.el("p",r.area,"muted small"));
        label.append(input,txt);card.append(label);
      }
      card.append(this.el("p",shown.length+" of "+rows.length+" displayed","muted"));
    } else if (view==="batteries") {
      card.append(this.el("p","All monitored sensors, lowest battery first","muted small"));
      const batteryMin=r=>Math.min(...(r.batteries.length?r.batteries.map(b=>b.value??-1):[-1]));
      const ordered=[...rows].sort((x,y)=>batteryMin(x)-batteryMin(y));
      for(const sensor of ordered){
        const box=this.el("div",undefined,"battery-entry"),r=this.el("div",undefined,"battery-name");
        const values=sensor.batteries.map(b=>b.value).filter(v=>v!==null);
        const value=values.length?Math.min(...values):null;
        const name=this.el("strong",llName(sensor.name));name.title=sensor.name;r.append(name,this.el("span",value===null?"Unknown":value+"%",sensor.battery_warning==="critical"?"danger":sensor.battery_warning||value===null?"warn":"good"));
        box.append(r);
        if(value!==null){const p=this.el("progress");p.max=100;p.value=value;p.setAttribute("aria-label",sensor.name+" battery level");p.className=sensor.battery_warning==="critical"?"critical":sensor.battery_warning==="low"?"low":"";box.append(p);}
        if(sensor.batteries.length>1)for(const b of sensor.batteries)box.append(this.el("p",b.entity_id+" — "+(b.value===null?"Unknown":b.value+"%"),"muted small"));
        const snooze=sensor.battery_snooze;
        if(sensor.battery_warning==="critical")box.append(this.el("p","Critical battery — snooze unavailable while override is active.","danger small"));
        if(snooze){
          const parts=[];if(snooze.until!==null&&snooze.until!==undefined)parts.push("until "+this.format(snooze.until));if(snooze.level!==null&&snooze.level!==undefined)parts.push("at "+snooze.level+"% or lower");
          box.append(this.el("p","Battery warning snoozed "+parts.join(" or ")+(parts.length>1?", whichever comes first":""),"muted small"));
        }
        if(this._hass.user?.is_admin){
          const controls=this.el("div",undefined,"battery-actions");
          if(sensor.battery_warning==="low")controls.append(this.button(snooze?"Edit snooze":"Snooze",()=>this.openBatterySnooze(sensor,value)));
          if(snooze)controls.append(this.button("Resume warnings",async()=>{try{await this.ws("leak_listener/battery/snooze",{key:sensor.photo_key,operation:"resume"});}catch(_){}}));
          if(controls.childElementCount)box.append(controls);
        }
        card.append(box);
      }
    } else if (view==="settings") {
      card.append(this.el("p","Monitoring thresholds are shared across devices and retained after restart.","muted"));
      const fields={};
      for(const [key,label,min,max,step] of [["battery_threshold","Low battery (%)",0,100,1],["critical_battery_threshold","Critical battery override (%; 0 disables)",0,100,1],["offline_minutes","Offline grace (minutes)",1,1440,1],["stale_hours","No sensor updates (hours; 0 disables)",0,720,1]]){
        const line=this.el("label",undefined,"row");
        const input=this.el("input");input.type="number";input.min=min;input.max=max;input.step=step;input.value=a[key];input.style.width="75px";input.style.height="auto";fields[key]=input;input.disabled=!this._hass.user?.is_admin;
        line.append(this.el("span",label,"grow"),input);card.append(line);
      }
      card.append(this.el("p","Sensor updates are routine reports such as battery, temperature or moisture readings. A long gap may suggest a dead battery or lost connection; cached readings are not proof of a live sensor.","muted small"));
      if(this._hass.user?.is_admin)card.append(this.button("Save monitoring settings",()=>{const values={};for(const [key,input] of Object.entries(fields)){if(!input.checkValidity()||input.value===""){input.reportValidity();return;}values[key]=Number(input.value);}this.command("configure",values);}));

    } else if(view==="testing") {
      if(this._hass.user?.is_admin)card.append(this.button("Send TEST notification to enabled channels",()=>this.command("test_notification")));
      card.append(this.el("h3","Physical sensor tests"));
      card.append(this.el("p","Start a test on a dry sensor, wet its contacts briefly, then dry them. Alerts still fire and are marked TEST. Complete within 15 minutes.","muted"));
      for(const r of rows){
        const box=this.el("div",undefined,"item");
        box.append(this.el("strong",r.name),this.el("p","Last passed: "+this.format(r.last_test),"small muted"));
        if(r.test_pending){box.append(this.el("p","Test in progress","warn"));if(this._hass.user?.is_admin)box.append(this.button("Cancel test",()=>this.command("cancel_test",{entity_id:r.entity_id})));}
        else if(r.state==="off"&&!r.incident){if(this._hass.user?.is_admin)box.append(this.button("Start physical test",()=>this.command("start_test",{entity_id:r.entity_id})));}
        else box.append(this.el("p","Dry sensor required","warn"));
        card.append(box);
      }
    } else if(view==="automations"){
      this.rules(card,a);
    } else if(view==="photos"){
      card.append(this.el("p","Add a photo of each sensor in its actual location. Click any thumbnail to enlarge. Photos stay in your Home Assistant storage, not GitHub.","muted"));
      const gallery=this.el("div",undefined,"photo-grid");
      for(const r of rows){const item=this.el("div",undefined,"item");item.append(this.el("strong",r.name),this.el("p",r.area,"muted small"));this.photo(r,item,true);gallery.append(item);}card.append(gallery);
    } else if(view==="timing"){
      this.alarmTiming(card,a);
    } else if(view==="buttons"){
      this.buttons(card,a);
    } else if(view==="destinations"){
      this.destinations(card,a);
    } else if(view==="recent"){
      this.recent(card,a);
    } else if(view==="history"){
      this.history(card,a);

    }
  }
}
LeakListenerCard.photoCache=new Map();
if (!customElements.get("leak-listener-card")) customElements.define("leak-listener-card", LeakListenerCard);
window.customCards=window.customCards||[];
window.customCards.push({type:"leak-listener-card",name:"Leak Listener",description:"Dynamic leak monitoring and incident controls"});

/* Built-in sidebar panel: no Lovelace resource registration required. */
class LeakListenerPanel extends HTMLElement {
  constructor(){
    super();this.attachShadow({mode:"open"});this._cards=[];this._page="overview";this._prefs=llPreferences();this._sections=new Map();
    this._media=window.matchMedia("(prefers-color-scheme: dark)");this._mediaChanged=()=>this.applyAppearance();
  }
  connectedCallback(){this._media.addEventListener?.("change",this._mediaChanged);}
  disconnectedCallback(){this._media.removeEventListener?.("change",this._mediaChanged);}
  set hass(hass){this._hass=hass;if(!this._ready)this.build();this.applyAppearance();for(const card of this._cards)card.hass=hass;this.updateAlertSummary();}
  set narrow(value){this._narrow=value;}
  set panel(value){this._panel=value;}
  set route(value){this._route=value;}
  applyAppearance(){
    const theme=this._prefs.theme==="auto"?((this._hass?.themes?.darkMode??this._media.matches)?"slate":"aqua"):this._prefs.theme;
    if(this.dataset.theme!==theme)this.dataset.theme=theme;
    if(this.dataset.density!==this._prefs.density)this.dataset.density=this._prefs.density;
  }
  setAppearance(key,value){this._prefs[key]=value;try{localStorage.setItem(LL_PREFS,JSON.stringify(this._prefs));}catch(_){}this.applyAppearance();}
  build(){
    const root=this.shadowRoot;root.replaceChildren();const style=document.createElement("style");
    style.textContent=`
:host{display:block;height:100%;overflow:auto;box-sizing:border-box;background:var(--primary-background-color);color:var(--primary-text-color);font-size:14px;--ll-card-pad:12px;--ll-item-pad:8px;--ll-item-margin:5px;--ll-battery-pad:7px;--ll-gauge:5px;--ll-thumb:76px;--ll-gap:10px}
:host([data-theme=aqua]){color-scheme:light;--primary-background-color:#deebed;--secondary-background-color:#e7f1f2;--card-background-color:#fff;--ll-section-surface:#f0f6f7;--ll-item-surface:#ffffff;--ll-item-border:#c0d5da;--ha-card-background:#fff;--primary-text-color:#18363f;--secondary-text-color:#526d75;--divider-color:#d5e3e5;--primary-color:#087788;--text-primary-color:#fff;--success-color:#247959;--warning-color:#98600a;--error-color:#b42330}
:host([data-theme=slate]){color-scheme:dark;--primary-background-color:#101923;--secondary-background-color:#24313e;--card-background-color:#1d2732;--ll-section-surface:#1b2b38;--ll-item-surface:#293c4c;--ll-item-border:#445b6e;--ha-card-background:#1d2732;--primary-text-color:#e4ebf3;--secondary-text-color:#a4b3c4;--divider-color:#344453;--primary-color:#78b8ef;--text-primary-color:#102131;--success-color:#75cca5;--warning-color:#efbf70;--error-color:#ff8585}
:host([data-density=comfortable]){--ll-card-pad:18px;--ll-item-pad:13px;--ll-item-margin:8px;--ll-battery-pad:13px;--ll-gauge:9px;--ll-thumb:130px;--ll-gap:15px}
header{display:flex;gap:10px;align-items:center;position:sticky;top:0;z-index:2;padding:8px 12px;padding-top:max(8px,env(safe-area-inset-top,0px));background:var(--card-background-color);border-bottom:1px solid var(--divider-color);box-sizing:border-box}h1{font-size:18px;line-height:1.2;margin:0;flex:1;min-width:0}header img{flex:none;display:block}header small{font-size:11px;color:var(--secondary-text-color);white-space:nowrap}button,select{font:inherit;color:var(--primary-text-color);background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:8px;padding:7px 10px;cursor:pointer;box-sizing:border-box}button:focus-visible,select:focus-visible,summary:focus-visible{outline:2px solid var(--primary-color);outline-offset:2px}
nav{display:flex;gap:6px;max-width:1600px;margin:auto;padding:8px 12px;box-sizing:border-box}nav button{min-width:0;display:flex;align-items:center;justify-content:center;gap:5px;white-space:nowrap;min-height:42px;border:0;background:transparent;color:var(--secondary-text-color)}nav button[aria-current=true]{background:var(--secondary-background-color);color:var(--primary-color);font-weight:650}nav ha-icon{--mdc-icon-size:19px}nav.subnav{padding-top:0}nav.subnav button{min-height:36px;border:1px solid var(--divider-color)}
.body{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,310px),1fr));gap:var(--ll-gap);max-width:1600px;margin:auto;padding:0 12px max(20px,env(safe-area-inset-bottom,0px));align-items:start;box-sizing:border-box}a{color:var(--primary-color)}.settings-column{display:flex;flex-direction:column;gap:var(--ll-gap);min-width:0}.settings-column>leak-listener-card{min-width:0}.settings-section{min-width:0;overflow:hidden;border:1px solid var(--divider-color);border-radius:12px;background:var(--ll-section-surface,var(--card-background-color))}.settings-section summary{cursor:pointer;font-weight:650;padding:12px;min-height:20px;overflow-wrap:anywhere}.settings-section[open] summary{border-bottom:1px solid var(--divider-color)}.alert-section-status{color:var(--error-color);font-size:12px;font-weight:650;margin-left:8px}.appearance{padding:12px;display:grid;gap:10px}.appearance label{display:flex;align-items:center;justify-content:space-between;gap:10px}.appearance select{max-width:65%;min-height:40px}.appearance p{font-size:12px;color:var(--secondary-text-color);margin:0}
@media(max-width:600px){header{padding-left:10px;padding-right:10px}nav.primary-nav{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px;padding:6px 8px}nav.primary-nav button{flex-direction:column;gap:2px;font-size:11px;padding:5px 2px;min-height:52px}nav.subnav{padding:0 8px 8px;overflow:auto}nav.subnav button{flex:1;min-height:44px}.body{grid-template-columns:minmax(0,1fr);padding-left:8px;padding-right:8px}header small{font-size:10px}header h1{font-size:17px}}
@media(pointer:coarse){header button,nav button,nav.subnav button,.appearance select{min-height:44px}.settings-section summary{min-height:44px;box-sizing:border-box}}
`;
    const header=document.createElement("header"),menu=document.createElement("button"),title=document.createElement("h1");
    menu.textContent="☰";menu.setAttribute("aria-label","Toggle sidebar");menu.onclick=()=>this.dispatchEvent(new CustomEvent("hass-toggle-menu",{bubbles:true,composed:true}));
    title.textContent="Leak Listener";const brand=document.createElement("img");brand.src="/leak_listener_static_121/icon.png";brand.alt="";brand.style.cssText="width:38px;height:38px;object-fit:contain;border-radius:8px";brand.onerror=()=>brand.remove();const version=document.createElement("small");version.textContent="v"+LL_VERSION;header.append(menu,brand,title,version);
    const nav=document.createElement("nav"),sub=document.createElement("nav"),body=document.createElement("main");nav.className="primary-nav";nav.setAttribute("aria-label","Leak Listener navigation");sub.className="subnav";sub.setAttribute("aria-label","Section navigation");body.className="body";
    this._nav=nav;this._sub=sub;this._body=body;root.append(style,header,nav,sub,body);this._ready=true;this.applyAppearance();this.show(this._page);
  }
  appearance(){
    const details=document.createElement("details");details.className="settings-section";details.open=this._sections.get("appearance")??true;details.addEventListener("toggle",()=>this._sections.set("appearance",details.open));
    const title=document.createElement("summary");title.textContent="Appearance";const box=document.createElement("div");box.className="appearance";
    for(const [key,label,options] of [["theme","Theme",[["auto","Follow Home Assistant"],["aqua","Aqua Modern"],["slate","Slate Professional"]]],["density","Display density",[["compact","Compact"],["comfortable","Comfortable"]]]]){
      const row=document.createElement("label");row.textContent=label;const select=document.createElement("select");for(const [id,name] of options){const o=document.createElement("option");o.value=id;o.textContent=name;select.append(o);}select.value=this._prefs[key];select.onchange=()=>this.setAppearance(key,select.value);row.append(select);box.append(row);
    }
    const note=document.createElement("p");note.textContent="Appearance is saved on this browser/device only. Monitoring and alarm settings remain shared.";box.append(note);details.append(title,box);return details;
  }
  updateAlertSummary(){
    if(!this._alertStatus)return;
    const attrs=this._hass?.states?.["sensor.leak_listener_status"]?.attributes;
    const count=Object.keys(attrs?.active_incidents||{}).length;
    this._alertStatus.textContent=count?" · "+count+" active leak"+(count===1?"":"s"):"";
  }
  show(page){
    this._alertStatus=null;this._page=page;this._nav.replaceChildren();this._sub.replaceChildren();this._body.replaceChildren();this._cards=[];
    const current=["selection","photos"].includes(page)?"selection":["settings","history"].includes(page)?"settings":page;
    for(const [id,label,icon] of [["overview","Overview","mdi:view-dashboard-outline"],["selection","Sensors","mdi:water-outline"],["automations","Alerts","mdi:bell-outline"],["settings","Settings","mdi:cog-outline"]]){
      const b=document.createElement("button"),i=document.createElement("ha-icon"),text=document.createElement("span");i.setAttribute("icon",icon);text.textContent=label;b.append(i,text);b.setAttribute("aria-current",String(current===id));b.onclick=()=>this.show(id);this._nav.append(b);
    }
    const subpages=current==="selection"?[["selection","Sensor selection"],["photos","Sensor photos"]]:current==="settings"?[["settings","Settings & recent events"],["history","Long-term history"]]:[];
    this._sub.style.display=subpages.length?"":"none";for(const [id,label] of subpages){const b=document.createElement("button");b.textContent=label;b.setAttribute("aria-current",String(page===id));b.onclick=()=>this.show(id);this._sub.append(b);}
    const views=page==="overview"?["overview","batteries"]:page==="selection"?["selection"]:page==="photos"?["photos"]:page==="automations"?["destinations","timing","automations"]:page==="history"?["history"]:["timing","settings","testing","destinations","buttons","recent","appearance"];
    this._body.style.gridTemplateColumns=["photos","automations","selection","history"].includes(page)?"minmax(0,1fr)":"";
    const collapsible=page==="settings"||page==="automations";
    const groups=page==="settings"?[["timing","recent"],["settings","appearance"],["testing"],["destinations","buttons"]]:views.map(view=>[view]);
    for(const group of groups){
      const target=page==="settings"?document.createElement("div"):this._body;
      if(page==="settings"){target.className="settings-column";this._body.append(target);}
      for(const view of group){
        if(view==="appearance"){target.append(this.appearance());continue;}
        const card=document.createElement("leak-listener-card");card.setConfig({view,section:collapsible});card.hass=this._hass;this._cards.push(card);
        if(collapsible){
          const details=document.createElement("details"),summary=document.createElement("summary");
          const sectionKey=page==="automations"?"alerts:"+view:view;
          details.className="settings-section";summary.textContent=LL_TITLES[view];
          details.open=this._sections.get(sectionKey)??(view!=="testing"&&view!=="buttons"&&view!=="recent");
          if(page==="automations"&&view==="automations"){
            const status=document.createElement("span");status.className="alert-section-status";status.setAttribute("aria-live","polite");summary.append(status);this._alertStatus=status;this.updateAlertSummary();
          }
          details.addEventListener("toggle",()=>this._sections.set(sectionKey,details.open));details.append(summary,card);target.append(details);
        }else target.append(card);
      }
    }
  }
}
if(!customElements.get("leak-listener-panel"))customElements.define("leak-listener-panel",LeakListenerPanel);
