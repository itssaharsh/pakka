// "Try your own photo". Without this file, or without an address here, the button stays hidden and the page is what it was.
const SERVICE = "https://saharsh7002--pakka-live-door.us-east.modal.direct";  // what "modal deploy live/service.py" prints for the door

const by = id => document.getElementById(id);
const button = by("try"), live = by("live"), form = by("send"), photo = by("photo"), said = by("said"), clock = by("clock"), result = by("result");
const MOST_BYTES = 20e6, MOST_WAIT = 12 * 60e3, SILENCE = 45e3;
const DOWN = "The live reader is not available right now. The saved packets below still show what Pakka does.";

class Refused extends Error {}  // the service answered, and its sentence is for the visitor

async function ask(path, body) {
  const reply = await fetch(SERVICE + path, {method: "POST", body, signal: AbortSignal.timeout(body ? 240e3 : 20e3)});
  const answer = await reply.json();
  if (!reply.ok) throw new Refused(answer.say);
  return answer;
}

let waking = null, began, asleep;
const wake = () => waking ??= untilAwake().finally(() => waking = null);

async function untilAwake() {
  let heard = began = Date.now();
  asleep = false;
  while (Date.now() - began < MOST_WAIT) {
    try {
      const {ready} = await ask("/wake");
      heard = Date.now();
      if (ready) return;
      if (!asleep) sayAsleep();
      asleep = true;
    } catch (e) {
      if (e instanceof Refused || Date.now() - heard > SILENCE) throw e;  // the door itself needs some seconds to start
    }
    await new Promise(done => setTimeout(done, 4000));
  }
  throw new Error("it did not wake up");
}

const sayAsleep = () => say("Patram is waking up. After a pause this takes a few minutes. " + (form.elements.go.disabled ? "Your photo is read as soon as it is awake." : "You can choose your photo now."), began);

let ticking;
function say(text, since) {  // since: something is still going on, so show how long
  said.textContent = text;
  clearInterval(ticking);
  clock.textContent = "";
  if (!since) return;
  const tick = () => {
    const s = Math.round((Date.now() - since) / 1000);
    clock.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  };
  tick();
  ticking = setInterval(tick, 1000);
}

const explain = e => say(e instanceof Refused ? e.message : DOWN);

if (SERVICE) button.hidden = false;

button.onclick = () => {
  live.hidden = !live.hidden;
  button.setAttribute("aria-expanded", !live.hidden);
  if (live.hidden) return;
  photo.focus();
  say("Looking whether Patram is awake.");
  wake().then(() => form.elements.go.disabled || say("Patram is awake."), explain);
};

form.onsubmit = async event => {
  event.preventDefault();
  const file = photo.files[0];
  const wrong = !file ? "Choose a photo or a PDF first."
    : file.type && !photo.accept.split(",").includes(file.type) ? "This is not a photo or a PDF. Choose a JPEG, PNG or WebP photo, or a PDF."
    : file.size > MOST_BYTES ? "This file is larger than 20 MB. Choose a smaller one." : "";
  if (wrong) {
    say(wrong);
    return photo.focus();
  }
  form.elements.go.disabled = true;
  result.replaceChildren();
  try {
    if (waking && asleep) sayAsleep();
    await wake();
    say("Patram is reading. Most pages take less than a minute.", Date.now());
    show(file, await ask("/read", new Blob([file])));  // a plain Blob has no type, so the browser sends one simple request
  } catch (e) {
    explain(e);
  }
  form.elements.go.disabled = false;
};

function show(file, answer) {
  if (file.type !== "application/pdf") {
    const figure = document.createElement("figure"), img = new Image();
    img.src = URL.createObjectURL(file);
    img.alt = "Your photo";
    figure.append(img);
    result.append(figure);
  }
  const table = document.createElement("div");
  table.innerHTML = answer.html;  // made by pakka/show.py, which escapes every word that comes from the photo
  result.append(table);
  say(`Pakka read this as: ${answer.page}.`);
  said.scrollIntoView({block: "start"});
}
