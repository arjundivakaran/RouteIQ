const endpointList=document.getElementById("endpoints");
fetch("/openapi.json").then(response=>response.json()).then(spec=>{
  document.getElementById("version").textContent=spec.info.version;
  for(const [path,operations] of Object.entries(spec.paths)){
    for(const [method,operation] of Object.entries(operations)){
      const name=document.createElement("dt"),description=document.createElement("dd");
      name.textContent=method.toUpperCase()+" "+path;
      description.textContent=operation.summary;
      endpointList.append(name,description);
    }
  }
}).catch(()=>{endpointList.textContent="The OpenAPI schema is unavailable.";});
document.getElementById("send").onclick=async()=>{
  const output=document.getElementById("response");
  output.textContent="Computing…";
  try{
    const body=JSON.stringify(JSON.parse(document.getElementById("example-request").value));
    const response=await fetch("/api/routes",{method:"POST",headers:{"Content-Type":"application/json"},body});
    output.textContent=`HTTP ${response.status}\n`+JSON.stringify(await response.json(),null,2);
  }catch(error){output.textContent=error.message;}
};
