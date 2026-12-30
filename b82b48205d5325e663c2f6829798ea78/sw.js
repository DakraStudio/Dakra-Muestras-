self.addEventListener("install",()=>self.skipWaiting());
self.addEventListener("activate",e=>e.waitUntil(self.clients.claim()));
self.addEventListener("push",e=>{let d={};try{d=e.data.json()}catch(x){}
  e.waitUntil(Promise.all([self.registration.showNotification(d.a||"Hay algo nuevo",{body:d.b||"",icon:"192.png",tag:d.c||"n"}),self.navigator.setAppBadge?self.navigator.setAppBadge(1).catch(()=>{}):0]))});
self.addEventListener("notificationclick",e=>{e.notification.close();e.waitUntil(self.clients.matchAll({type:"window"}).then(l=>l[0]?l[0].focus():self.clients.openWindow("./")))});
