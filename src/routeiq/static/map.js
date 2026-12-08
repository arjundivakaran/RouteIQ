const RADIUS = 6371008.8;
const RAD = Math.PI / 180;
export const COLORS = ["#007c68", "#b64a21", "#3259c7", "#943f92", "#866500", "#087b9f", "#91542a"];

export class RouteMap {
  constructor(canvas, scale, callbacks) {
    this.canvas = canvas;
    this.context = canvas.getContext("2d");
    this.scale = scale;
    this.callbacks = callbacks;
    this.routes = [];
    this.visible = new Set();
    this.selected = 0;
    this.endpoints = {};
    this.frame = 0;
    new ResizeObserver(() => this.paintSoon()).observe(canvas);
    canvas.addEventListener("wheel", event => {
      if (!this.view) return;
      event.preventDefault();
      this.zoom(event.deltaY < 0 ? 1.2 : 1 / 1.2, this.pointer(event));
    }, {passive:false});
    canvas.addEventListener("pointerdown", event => {
      if (!this.view || event.button !== 0) return;
      canvas.setPointerCapture(event.pointerId);
      this.drag = {point: this.pointer(event), view: {...this.view}, moved:false};
    });
    canvas.addEventListener("pointermove", event => {
      if (!this.drag) return;
      const [x,y] = this.pointer(event);
      const [sx,sy] = this.drag.point;
      if (Math.hypot(x-sx,y-sy) > 4) this.drag.moved = true;
      if (this.drag.moved) {
        this.view.x = this.drag.view.x - (x-sx)/this.view.zoom;
        this.view.y = this.drag.view.y + (y-sy)/this.view.zoom;
        this.paintSoon();
      }
    });
    canvas.addEventListener("pointerup", event => {
      if (!this.drag) return;
      if (!this.drag.moved) this.click(this.pointer(event));
      this.drag = null;
    });
    canvas.addEventListener("pointercancel", () => { this.drag = null; });
    canvas.addEventListener("keydown", event => {
      if (!this.view) return;
      if (["+", "=","-"].includes(event.key)) {
        event.preventDefault();
        this.zoom(event.key === "-" ? .8 : 1.25);
        return;
      }
      const step = 44/this.view.zoom;
      const offsets = {ArrowUp:[0,step], ArrowDown:[0,-step], ArrowLeft:[-step,0], ArrowRight:[step,0]};
      if (offsets[event.key]) {
        event.preventDefault();
        this.view.x += offsets[event.key][0]; this.view.y += offsets[event.key][1];
        this.paintSoon();
      }
    });
  }
  load(data) {
    const first = data.nodes[0];
    this.anchor = {lon:first[1], lat:first[2], cosine:Math.cos(first[2]*RAD)};
    this.nodes = new Map(data.nodes.map(([id,lon,lat]) => [id,this.world(lon,lat)]));
    this.chargers = data.chargers;
    this.network = new Path2D();
    for (const [from,to] of data.roads) {
      const a=this.nodes.get(from), b=this.nodes.get(to);
      if (a && b) { this.network.moveTo(...a); this.network.lineTo(...b); }
    }
    this.routes=[]; this.visible.clear(); this.selected=0; this.endpoints={};
    this.fit();
  }
  world(lon,lat) {
    return [(lon-this.anchor.lon)*RADIUS*RAD*this.anchor.cosine, (lat-this.anchor.lat)*RADIUS*RAD];
  }
  geo(x,y) {
    return {lon:this.anchor.lon + x/(RADIUS*RAD*this.anchor.cosine), lat:this.anchor.lat + y/(RADIUS*RAD)};
  }
  setRoutes(routes) {
    this.routes = routes.map(route => route.coordinates.map(([lon,lat])=>this.world(lon,lat)));
    this.visible = new Set(this.routes.keys());
    this.selected = 0;
    this.fit();
  }
  fit(index) {
    if (!this.nodes) return;
    const all = [...this.visible].flatMap(key=>this.routes[key] || []);
    const points = index === undefined ? (all.length ? all : this.nodes.values()) : this.routes[index];
    if (!points) return;
    let left=Infinity,right=-Infinity,bottom=Infinity,top=-Infinity;
    for (const [x,y] of points) { left=Math.min(left,x);right=Math.max(right,x);bottom=Math.min(bottom,y);top=Math.max(top,y); }
    const {width,height}=this.canvas.getBoundingClientRect();
    this.view={x:(left+right)/2,y:(bottom+top)/2,zoom:Math.min((width-60)/Math.max(65,right-left),(height-60)/Math.max(65,top-bottom))};
    this.paintSoon();
  }
  pointer(event) {
    const rect=this.canvas.getBoundingClientRect();
    return [event.clientX-rect.left,event.clientY-rect.top];
  }
  toScreen([x,y]) {
    return [(x-this.view.x)*this.view.zoom+this.canvas.clientWidth/2, (this.view.y-y)*this.view.zoom+this.canvas.clientHeight/2];
  }
  toWorld([x,y]) {
    return [this.view.x+(x-this.canvas.clientWidth/2)/this.view.zoom, this.view.y-(y-this.canvas.clientHeight/2)/this.view.zoom];
  }
  zoom(factor,point=[this.canvas.clientWidth/2,this.canvas.clientHeight/2]) {
    if(!this.view)return;
    const before=this.toWorld(point);
    this.view.zoom=Math.min(15,Math.max(.009,this.view.zoom*factor));
    const after=this.toWorld(point);
    this.view.x+=before[0]-after[0]; this.view.y+=before[1]-after[1];
    this.paintSoon();
  }
  click(point) {
    if (!this.callbacks.picking()) {
      let selected, distance=10;
      for (const index of this.visible) {
        const points=this.routes[index].map(p=>this.toScreen(p));
        for(let i=1;i<points.length;i++) {
          const d=segmentDistance(point,points[i-1],points[i]);
          if(d<distance){distance=d;selected=index;}
        }
      }
      if(selected!==undefined) this.callbacks.route(selected);
      return;
    }
    this.callbacks.point(this.geo(...this.toWorld(point)));
  }
  paintSoon() {
    if(!this.frame) this.frame=requestAnimationFrame(()=>{this.frame=0;this.paint();});
  }
  paint() {
    if(!this.view)return;
    const {canvas,context:ctx}=this, width=canvas.clientWidth,height=canvas.clientHeight;
    const ratio=Math.min(2,devicePixelRatio||1);
    if(canvas.width!==Math.round(width*ratio)||canvas.height!==Math.round(height*ratio)){
      canvas.width=Math.round(width*ratio);canvas.height=Math.round(height*ratio);
    }
    const css=getComputedStyle(canvas), theme=name=>css.getPropertyValue(name).trim();
    ctx.setTransform(ratio,0,0,ratio,0,0);
    ctx.clearRect(0,0,width,height);
    const grid=niceDistance(95/this.view.zoom);
    const pixels=grid*this.view.zoom;
    const [zeroX,zeroY]=this.toScreen([0,0]);
    ctx.strokeStyle=theme("--grid");ctx.lineWidth=1;ctx.beginPath();
    for(let x=((zeroX%pixels)+pixels)%pixels;x<width;x+=pixels){ctx.moveTo(x,0);ctx.lineTo(x,height);}
    for(let y=((zeroY%pixels)+pixels)%pixels;y<height;y+=pixels){ctx.moveTo(0,y);ctx.lineTo(width,y);}
    ctx.stroke();
    ctx.save();
    ctx.translate(zeroX,zeroY);ctx.scale(this.view.zoom,-this.view.zoom);
    ctx.strokeStyle=theme("--road");ctx.lineWidth=1.1/this.view.zoom;ctx.stroke(this.network);ctx.restore();
    const order=[...this.visible].sort((a,b)=>Number(a===this.selected)-Number(b===this.selected));
    for(const index of order){
      const points=this.routes[index];if(!points?.length)continue;
      ctx.beginPath();ctx.moveTo(...this.toScreen(points[0]));
      for(const point of points.slice(1))ctx.lineTo(...this.toScreen(point));
      const active=index===this.selected;
      ctx.lineCap="round";ctx.lineJoin="round";
      if(active){ctx.strokeStyle="#fff";ctx.lineWidth=7;ctx.stroke();}
      ctx.strokeStyle=COLORS[index%COLORS.length];ctx.lineWidth=active?4.5:2.4;ctx.stroke();
    }
    const mark=(id,label,color)=>{
      if(!this.nodes.has(id))return;
      const [x,y]=this.toScreen(this.nodes.get(id));
      ctx.beginPath();ctx.arc(x,y,10,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();
      ctx.strokeStyle="#fff";ctx.lineWidth=1.5;ctx.stroke();
      ctx.font="bold 11px system-ui";ctx.fillStyle="#fff";ctx.textAlign="center";ctx.textBaseline="middle";ctx.fillText(label,x,y);
    };
    for(const id of this.chargers)mark(id,"C","#84550b");
    mark(this.endpoints.origin?.id,"A","#006759");mark(this.endpoints.destination?.id,"B","#a34227");
    this.scale.style.width=pixels+"px";
    this.scale.textContent=grid>=1000?`${grid/1000} km`:`${grid} m`;
  }
}

function segmentDistance([x,y],[ax,ay],[bx,by]){
  const dx=bx-ax,dy=by-ay;
  const t=Math.max(0,Math.min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy||1)));
  return Math.hypot(x-ax-t*dx,y-ay-t*dy);
}

function niceDistance(value){
  const unit=10**Math.floor(Math.log10(value));
  return ([1,2,5].reverse().find(n=>n*unit<=value)||1)*unit;
}
