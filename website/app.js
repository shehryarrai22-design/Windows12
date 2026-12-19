const $ = (id) => document.getElementById(id);
const startMenu = $("start-menu");
const appWindow = $("app-window");
const toast = $("toast");
const titles = {computer:"This PC",browser:"Browser",settings:"Settings",about:"About Windows 12"};
const views = {
  computer: '<h2>This PC</h2><p>Your Windows 12 workspace is ready.</p><span class="info-chip">Local Disk (C:)</span><span class="info-chip">Documents</span><span class="info-chip">Pictures</span>',
  browser: '<h2>Welcome to Browser</h2><p>The Windows 12 browser preview. Web browsing will be connected in a later development step.</p><span class="info-chip">New tab</span><span class="info-chip">Favorites</span>',
  settings: '<h2>Settings</h2><p>Personalize your Windows 12 experience.</p><span class="info-chip">Personalization</span><span class="info-chip">Display</span><span class="info-chip">System</span><span class="info-chip">About</span>',
  about: '<h2>Windows 12 Preview</h2><p>A new desktop experience created by Shehryar Rai.</p><span class="info-chip">Midnight Aurora</span><span class="info-chip">Website prototype</span><span class="info-chip">Early preview</span>'
};
function updateClock(){
  const now = new Date();
  const time = now.toLocaleTimeString([], {hour:"2-digit",minute:"2-digit"});
  const date = now.toLocaleDateString([], {weekday:"short",month:"short",day:"numeric"});
  $("top-clock").textContent = time;
  $("tray-clock").textContent = time;
  $("top-date").textContent = date;
}
function showToast(message){
  toast.textContent = message;
  toast.classList.remove("hidden");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(()=>toast.classList.add("hidden"),2600);
}
function openApp(name){
  if(!views[name]) return;
  startMenu.classList.add("hidden");
  $("window-title").textContent = titles[name];
  $("window-content").innerHTML = views[name];
  appWindow.classList.remove("hidden");
}
$("start-button").addEventListener("click",()=>startMenu.classList.toggle("hidden"));
$("search-button").addEventListener("click",()=>{startMenu.classList.remove("hidden");showToast("Search is coming in a future update.");});
$("close-window").addEventListener("click",()=>appWindow.classList.add("hidden"));
$("explore-button").addEventListener("click",()=>openApp("about"));
$("power-button").addEventListener("click",()=>showToast("Power options will be added to the operating-system build."));
$("tray-button").addEventListener("click",()=>showToast("System controls preview"));
document.querySelectorAll("[data-app]").forEach(button=>button.addEventListener("click",()=>openApp(button.dataset.app)));
document.addEventListener("keydown",event=>{
  if(event.key==="Escape"){startMenu.classList.add("hidden");appWindow.classList.add("hidden");}
  if((event.metaKey||event.ctrlKey)&&event.key.toLowerCase()==="k"){event.preventDefault();startMenu.classList.toggle("hidden");}
});
updateClock();
setInterval(updateClock,15000);


// Play the Windows 12 startup animation before showing the desktop.
window.addEventListener("load", () => {
  const bootScreen = document.getElementById("boot-screen");
  if (!bootScreen) return;
  window.setTimeout(() => bootScreen.classList.add("is-finished"), 5200);
  window.setTimeout(() => bootScreen.remove(), 5900);
});
