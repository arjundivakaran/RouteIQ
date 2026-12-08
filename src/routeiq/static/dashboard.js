import {RouteMap, COLORS} from "./map.js";

const by = id => document.getElementById(id);
const labels = {
  shortest:["Shortest","Minimise road distance"],
  fastest:["Fastest","Minimise estimated driving time"],
  balanced:["Balanced","Trade off time, distance and road fit"],
  "vehicle-friendly":["Vehicle-friendly","Prefer roads that better fit this vehicle"],
  comfort:["Comfort","Prefer gentler turns and smoother roads"],
  commercial:["Commercial vehicle","Use the selected commercial vehicle's access and fit model"],
  "night-comfort":["Night comfort","Prefer mapped lighting and nearby activity"],
  "fuel-efficient":["Fuel-efficient","Minimise estimated fuel volume"],
  economic:["Minimum estimated fuel cost","Minimise estimated fuel spend at the entered price"],
  "ev-energy":["EV energy-efficient","Minimise battery use while retaining the reserve"],
  "ev-charging":["EV charging-aware","Minimise journey time with a battery reserve and compatible static chargers"]
};
const groups = {
  General:["shortest","fastest","balanced"],
  "Vehicle and comfort":["vehicle-friendly","comfort","commercial","night-comfort"],
  Economy:["fuel-efficient","economic"],
  Electric:["ev-energy","ev-charging"]
};
const fields = {width:["Width (m)",.01],height:["Height (m)",.01],mass:["Mass (kg)",1],
  length:["Length (m)",.01],clearance:["Clearance (m)",.001],turning_radius:["Turning radius (m)",.01],
  battery:["Capacity (kWh)",0],consumption:["Baseline kWh/km",.001],charge_kw:["Charge power (kW)",.01],
  connector:["Connector",null],fuel_l_per_100km:["Fuel (L/100 km)",.01]};
const fieldLabels = {width:"Road width",surface:"Surface",elevation:"Elevation",lighting:"Lighting",speed:"Speed limit",
  access_tags:"Access tags",posted_dimension_limits:"Posted dimension limits",facilities:"Nearby mapped facilities",length:"Length"};
const pickButtons={origin:by("pick-start"),destination:by("pick-end")};
let data, datasetVersion=0, routeVersion=0, selection=null, routes=[], selected=0;
let endpoints={};
const lookups={};
const routeMap=new RouteMap(by("map"),by("scale"),{picking:()=>selection,route:selectRoute,point:pickLocation});

function el(tag,text,parent){
  const node=document.createElement(tag);
  if(text!==undefined)node.textContent=text;
  if(parent)parent.append(node);
  return node;
}
function status(text){by("status").textContent=text;}
function showError(error){if(error.name!=="AbortError")status(error.message);}
async function json(url,options){
  const response=await fetch(url,options);
  const body=await response.json();
  if(!response.ok)throw Error(typeof body.detail==="string"?body.detail:"Route request failed.");
  return body;
}
function locationURL(query){
  return "/api/locations/"+by("dataset").value+"?"+new URLSearchParams({q:query});
}
function setting(name){return by("vehicle-"+name);}
for(const [key,[name,min]] of Object.entries(fields)){
  const input=el("input",undefined,el("label",name,by("overrides")));
  input.id="vehicle-"+key;
  if(min!==null){input.type="number";input.min=min;input.max=1000000;input.step="any";}
  if(key==="battery")input.addEventListener("input",showProfiles);
}
function pick(field){
  selection=selection===field?null:field;
  for(const [name,button] of Object.entries(pickButtons))button.setAttribute("aria-pressed",String(name===selection));
}
function updateEndpoints(){
  routeMap.endpoints=endpoints;
  routeMap.paintSoon();
}
function setEndpoint(field,place){
  if(place)endpoints[field]=place;else delete endpoints[field];
  by(field).value=place?.label||"";
  by(field+"-raw").value=place?.id||"";
  by(field+"-options").replaceChildren();
  updateEndpoints();
}
function placeForId(id){
  const row=data?.nodesById.get(id);
  if(!row)throw Error("This node ID is outside the selected road network.");
  return {id,label:row[3]||`${row[2].toFixed(5)}, ${row[1].toFixed(5)}`,lon:row[1],lat:row[2]};
}
async function pickLocation({lat,lon}){
  const field=selection, version=datasetVersion;
  if(!field)return;
  try{
    const [place]=await json(locationURL(lat+","+lon));
    if(version!==datasetVersion||selection!==field)return;
    setEndpoint(field,place);
    resetResults();
    pick(field==="origin"?"destination":null);
    status(place.snap_metres?`Snapped to a road node ${place.snap_metres} m away.`:"Location selected.");
  }catch(error){showError(error);}
}
function resetResults(){
  routeVersion++;
  routes=[];selected=0;
  if(data)routeMap.setRoutes([]);
  by("legend").replaceChildren();
  by("results").replaceChildren(el("p","Choose two locations, or load a sample trip to explore the available objectives."));
  by("route-count").textContent="";
  by("submit").disabled=!data;
  status("");
}
for(const field of ["origin","destination"]){
  let timer;
  const input=by(field), box=by(field+"-options");
  input.addEventListener("input",()=>{
    delete endpoints[field];updateEndpoints();resetResults();
    clearTimeout(timer);lookups[field]?.abort();box.replaceChildren();
    const query=input.value.trim(), version=datasetVersion;
    if(query.length<2)return;
    timer=setTimeout(async()=>{
      const controller=new AbortController();lookups[field]=controller;
      try{
        const matches=await json(locationURL(query),{signal:controller.signal});
        if(version!==datasetVersion||query!==input.value.trim())return;
        box.replaceChildren();
        for(const place of matches.slice(0,5)){
          const button=el("button",place.label,box);button.type="button";
          button.onclick=()=>{setEndpoint(field,place);status("");by(field).focus();};
        }
      }catch(error){showError(error);}
    },180);
  });
  input.addEventListener("keydown",event=>{
    if(event.key==="ArrowDown"&&box.firstElementChild){event.preventDefault();box.firstElementChild.focus();}
    if(event.key==="Escape"){lookups[field]?.abort();box.replaceChildren();}
  });
}
async function resolve(field){
  if(endpoints[field])return endpoints[field];
  const query=by(field).value.trim();
  if(!query)throw Error("Choose both a start and a destination.");
  const matches=await json(locationURL(query));
  if(!matches.length)throw Error(`Choose a valid ${field==="origin"?"start":"destination"} from the local suggestions.`);
  if(matches.length>1)throw Error("Choose one of the matching locations before comparing routes.");
  return matches[0];
}
function showProfiles(){
  if(!data)return;
  const name=by("vehicle").value, vehicle=data.vehicles[name];
  const capacity=setting("battery").value;
  const electric=(capacity===""?vehicle.battery:Number(capacity))>0;
  by("battery").hidden=!electric;
  by("soc").disabled=by("reserve").disabled=!electric;
  const applicable=new Set(data.profiles[name].filter(p=>!["economic","fuel-efficient","ev-energy","ev-charging"].includes(p)));
  for(const p of electric?groups.Electric:groups.Economy)applicable.add(p);
  const menu=by("preferred"), comparisons=by("profiles"), previous=menu.value;
  const previousChecks=[...comparisons.querySelectorAll("input:checked")].map(input=>input.value);
  menu.replaceChildren();comparisons.replaceChildren();
  for(const [group,profiles] of Object.entries(groups)){
    const choices=profiles.filter(p=>applicable.has(p));
    if(!choices.length)continue;
    const optgroup=el("optgroup",undefined,menu);optgroup.label=group;
    for(const key of choices){
      const option=el("option",labels[key][0],optgroup);option.value=key;
      const row=el("label",undefined,comparisons);row.className="check";
      const input=el("input",undefined,row);input.type="checkbox";input.value=key;
      input.checked=previousChecks.includes(key)||(!previousChecks.length&&["shortest","fastest"].includes(key));
      row.append(labels[key][0]);input.onchange=objectiveChanged;
    }
  }
  menu.value=applicable.has(previous)?previous:"balanced";
  objectiveChanged();
}
function objectiveChanged(){
  const key=by("preferred").value;
  by("objective-help").textContent=labels[key]?.[1]||"";
  by("objective-count").textContent=by("profiles").querySelectorAll("input:checked").length||"";
}
function vehicleChanged(){
  if(!data)return;
  const vehicle=data.vehicles[by("vehicle").value], evidence=by("vehicle-evidence");
  evidence.replaceChildren();
  if(vehicle.spec_source){
    const link=el("a","Manufacturer specification",evidence);link.href=vehicle.spec_source;
    evidence.append(" · gross vehicle mass");
  }else evidence.textContent="Illustrative vehicle parameters";
  for(const key of Object.keys(fields)){setting(key).value="";setting(key).placeholder=vehicle[key];}
  showProfiles();
}
async function loadDataset(){
  const version=++datasetVersion;
  data=null;resetResults();
  for(const field of ["origin","destination"]){lookups[field]?.abort();setEndpoint(field,null);}
  status("Loading road network…");
  try{
    const metadata=await json("/api/map/"+by("dataset").value);
    if(version!==datasetVersion)return;
    data=metadata;data.nodesById=new Map(data.nodes.map(row=>[row[0],row]));
    const network=metadata.source, synthetic=network.kind==="synthetic";
    by("map-subtitle").textContent=network.label;
    const source=by("source");source.replaceChildren();
    if(network.license){
      const link=el("a",network.attribution,source);link.href=network.license;
      source.append(` · ODbL · ${network.timestamp.slice(0,10)}`);
    }else source.textContent="Synthetic geometry, elevation and charge point.";
    by("data-info").textContent=synthetic
      ?"Simulated roads, surveyed-model inputs and a fictional charger. Charging power and availability are model assumptions."
      :`${metadata.nodes.length.toLocaleString()} road nodes within the bundled Kochi extract. Elevation unavailable. ${metadata.chargers.length} bundled charging locations. Turn relations: ${network.turn_relations_imported||0}. Unknown road attributes remain unverified.`;
    const vehicle=by("vehicle");vehicle.replaceChildren();
    for(const name of Object.keys(data.vehicles)){
      const option=el("option",name,vehicle);option.value=name;
    }
    vehicle.value=synthetic?"Electric hatchback":"Compact hatchback";
    by("preferred").replaceChildren();by("profiles").replaceChildren();
    vehicleChanged();
    routeMap.load(data);pick(null);by("submit").disabled=false;
    status("Road network ready.");
  }catch(error){if(version===datasetVersion)showError(error);}
}
function sample(){
  if(!data)return;
  resetResults();
  const synthetic=data.source.kind==="synthetic";
  setEndpoint("origin",placeForId(synthetic?"A":"9375966718"));
  setEndpoint("destination",placeForId(synthetic?"D":"5880734719"));
  if(synthetic){
    by("vehicle").value="Electric hatchback";vehicleChanged();
    by("soc").value="11.4";by("reserve").value="10";
    by("preferred").value="ev-charging";
    for(const input of by("profiles").querySelectorAll("input"))input.checked=input.value==="ev-energy";
    objectiveChanged();
  }
  status("Sample trip selected.");
}
function metric(parent,label,value,unit="",digits=2){
  if(value==null)return;
  const block=el("div",undefined,parent);
  el("dt",label,block);
  el("dd",typeof value==="number"?`${Number(value.toFixed(digits))}${unit?" "+unit:""}`:value,block);
}
function selectRoute(index){
  selected=index;routeMap.selected=index;routeMap.paintSoon();
  for(const card of by("results").querySelectorAll(".result-card")){
    const active=Number(card.dataset.route)===selected;
    card.classList.toggle("current",active);
    card.querySelector(".route-select").setAttribute("aria-pressed",active);
  }
  const detail=by("why");if(!detail)return;
  detail.replaceChildren(el("h3","Why this route?"));
  const route=routes[index];
  const explain=el("ul",undefined,detail);
  for(const reason of route.explanations)el("li",reason,explain);
  if(route.estimated_reserve_met===false)el("p","Estimated battery reserve would be missed.",detail).className="unavailable";
  for(const stop of route.charges){
    el("p",`Charge at ${stop.node} · ${stop.connector} · ${stop.minutes.toFixed(1)} min to ${stop.departure_soc}% · ${stop.source}`,detail).className="station";
  }
  const technical=el("details",undefined,detail);technical.className="section";technical.id="route-technical";
  el("summary","Data confidence and technical details",technical);
  const metrics=el("dl",undefined,technical);metrics.className="metrics";
  metric(metrics,"Road suitability",route.arsi,"/ 1");metric(metrics,"Vehicle fit",route.vsi,"/ 1");
  metric(metrics,"Sharp turns",route.sharp_direction_changes);metric(metrics,"Known ascent",route.known_ascent_m,"m");
  metric(metrics,"Mapped lit",route.mapped_lit_km,"km");metric(metrics,"Mapped unlit",route.mapped_unlit_km,"km");
  metric(metrics,"Mapped narrow",route.narrow_km,"km");
  el("p","Coverage by route distance. Missing attributes indicate uncertainty.",technical).className="hint";
  for(const [key,value] of Object.entries(route.coverage)){
    el("p",(fieldLabels[key]||key)+" · "+Object.entries(value).map(([kind,share])=>`${(share*100).toFixed(1)}% ${kind}`).join(", "),technical).className="hint";
  }
  const fit=el("button","Fit selected route",detail);
  fit.onclick=()=>{routeMap.visible.add(index);const toggle=by("show-"+index);if(toggle)toggle.checked=true;routeMap.fit(index);};
}
function render(result){
  routes=result.routes;selected=0;routeMap.setRoutes(routes);
  const box=by("results"),legend=by("legend");
  box.replaceChildren();legend.replaceChildren();
  by("route-count").textContent=`${routes.length} distinct`;
  for(const [profile,reason] of Object.entries(result.unavailable)){
    el("p",`${labels[profile]?.[0]||profile} · ${reason}`,box).className="unavailable";
  }
  routes.forEach((route,index)=>{
    const color=COLORS[index%COLORS.length], title=route.profiles.map(p=>labels[p]?.[0]||p).join(" · ");
    const card=el("article",undefined,box);card.className="result-card";card.dataset.route=index;card.style.setProperty("--route-color",color);
    const select=el("button",title,card);select.type="button";select.className="route-select";select.onclick=()=>selectRoute(index);
    if(route.recommended)el("p","Recommended",card).className="recommended";
    const values=el("dl",undefined,card);values.className="metrics";
    metric(values,"Distance",route.distance_km,"km");metric(values,"Driving",route.drive_minutes,"min",1);
    if(route.charges.length)metric(values,"Total",route.journey_minutes,"min",1);
    metric(values,"EV energy",route.energy_kwh,"kWh");metric(values,"Arrival SOC",route.arrival_soc,"%",1);
    metric(values,"Fuel",route.estimated_fuel_l,"L");metric(values,"Fuel cost",route.estimated_fuel_cost_inr,"₹",0);
    const text=el("label",undefined,legend);text.className="check";text.style.setProperty("--route-color",color);
    const check=el("input",undefined,text);check.type="checkbox";check.checked=true;check.id="show-"+index;
    el("span",undefined,text).className="swatch";text.append(title);
    check.onchange=()=>{if(check.checked)routeMap.visible.add(index);else routeMap.visible.delete(index);routeMap.paintSoon();};
  });
  if(routes.length){
    const detail=el("section",undefined,box);detail.className="reason";detail.id="why";selectRoute(0);
  }
  const warnings=el("details",undefined,box);warnings.className="section";
  el("summary","Restriction and data notes",warnings);
  for(const warning of result.restriction_warnings)el("p",warning,warnings);
}
by("trip").onsubmit=async event=>{
  event.preventDefault();
  const dataset=datasetVersion, run=++routeVersion;
  status("Comparing routes…");by("submit").disabled=true;
  try{
    const places=await Promise.all(["origin","destination"].map(resolve));
    if(dataset!==datasetVersion||run!==routeVersion)return;
    setEndpoint("origin",places[0]);setEndpoint("destination",places[1]);
    const preferred=by("preferred").value;
    const profiles=[preferred,...[...by("profiles").querySelectorAll("input:checked")].map(node=>node.value).filter(p=>p!==preferred)];
    const overrides={};
    for(const [key,[,min]] of Object.entries(fields)){
      const value=setting(key).value;
      if(value!=="")overrides[key]=min===null?value:Number(value);
    }
    const payload={dataset:by("dataset").value,origin:places[0].id,destination:places[1].id,
      vehicle:by("vehicle").value,profiles,overrides,soc:Number(by("soc").value),
      reserve:Number(by("reserve").value),fuel_price:Number(by("price").value),require_width:by("width-only").checked};
    if(by("departure").value)payload.departure=by("departure").value;
    const result=await json("/api/routes",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
    if(dataset!==datasetVersion||run!==routeVersion)return;
    render(result);
    status(routes.length?`${routes.length} distinct ${routes.length===1?"itinerary":"itineraries"}.`:"No route meets the selected constraints.");
  }catch(error){if(dataset===datasetVersion&&run===routeVersion)showError(error);}
  finally{if(dataset===datasetVersion&&run===routeVersion)by("submit").disabled=false;}
};
by("example").onclick=sample;
by("vehicle").onchange=vehicleChanged;
by("preferred").onchange=objectiveChanged;
by("dataset").onchange=loadDataset;
by("reset").onclick=resetResults;
by("clear").onclick=()=>{setEndpoint("origin",null);setEndpoint("destination",null);resetResults();};
by("swap").onclick=()=>{
  const {origin,destination}=endpoints;
  const start=by("origin").value,end=by("destination").value;
  setEndpoint("origin",destination);setEndpoint("destination",origin);
  if(!destination)by("origin").value=end;if(!origin)by("destination").value=start;
  resetResults();
};
by("use-node-ids").onclick=()=>{
  try{
    const places=["origin","destination"].map(field=>placeForId(by(field+"-raw").value.trim()));
    setEndpoint("origin",places[0]);setEndpoint("destination",places[1]);resetResults();
  }catch(error){showError(error);}
};
for(const [field,button] of Object.entries(pickButtons))button.onclick=()=>pick(field);
by("zoom-in").onclick=()=>routeMap.zoom(1.3);
by("zoom-out").onclick=()=>routeMap.zoom(1/1.3);
by("fit-all").onclick=()=>routeMap.fit();
const theme=by("theme");
theme.onclick=()=>{
  document.documentElement.dataset.theme=document.documentElement.dataset.theme==="dark"?"light":"dark";
  theme.setAttribute("aria-pressed",String(document.documentElement.dataset.theme==="dark"));
  routeMap.paintSoon();
};
loadDataset();
