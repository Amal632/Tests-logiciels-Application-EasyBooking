const rooms = document.querySelector("#rooms");
const roomStatus = document.querySelector("#room-status");
const booking = document.querySelector("#booking");
const controls = document.querySelector("#booking-controls");
const date = document.querySelector("#booking-date");
const hour = document.querySelector("#booking-hour");
const slotStatus = document.querySelector("#slot-status");
const confirmBooking = document.querySelector("#confirm-booking");
const historyPanel = document.querySelector("#history");
const historyStatus = document.querySelector("#history-status");
const bookingTime = new Intl.DateTimeFormat("fr-FR", { dateStyle: "long", timeStyle: "short" });

const bookingPhoto = document.querySelector("#booking-photo");
const roomPhotos = new Map([
  ["demo-azur", { file: "azur.jpg", alt: "Lit double et tête de lit bleu clair" }],
  ["demo-lilas", { file: "lilas.jpg", alt: "Deux lits doubles aux textiles lilas" }],
  ["demo-terracotta", { file: "terracotta.jpg", alt: "Chambre familiale aux tons terracotta" }],
]);

function showRoomPhoto(image, photo) {
  image.hidden = !photo;
  if (!photo) {
    image.removeAttribute("src");
    image.alt = "";
    return;
  }
  image.alt = photo.alt;
  image.src = "/assets/images/" + photo.file;
}

let selectedRoom;
let verifiedSlot;
let sessionVersion = 0;

for (let value = 0; value < 24; value += 1) {
  const padded = String(value).padStart(2, "0");
  hour.add(new Option(padded + ":00", padded));
}

function resetSlot() {
  verifiedSlot = undefined;
  confirmBooking.hidden = true;
  slotStatus.textContent = "";
}

function chooseRoom(room) {
  selectedRoom = room;
  resetSlot();
  const now = new Date();
  const localToday = new Date(now.getTime() - now.getTimezoneOffset() * 60000);
  date.min = localToday.toISOString().slice(0, 10);
  document.querySelector("#booking-title").textContent = "Réserver " + room.name;
  showRoomPhoto(bookingPhoto, roomPhotos.get(room.id));
  booking.hidden = false;
  date.focus();
}

async function loadRooms(version) {
  roomStatus.textContent = "Chargement des chambres…";
  try {
    const data = await request("/rooms");
    if (version !== sessionVersion) return;
    rooms.replaceChildren(...data.map((room) => {
      const item = document.createElement("li");
      const name = document.createElement("strong");
      const capacity = document.createElement("span");
      const button = document.createElement("button");
      name.textContent = room.name;
      capacity.textContent = room.capacity + (room.capacity === 1 ? " personne" : " personnes");
      button.type = "button";
      button.textContent = "Choisir " + room.name;
      button.addEventListener("click", () => chooseRoom(room));
      const photo = roomPhotos.get(room.id);
      if (photo) {
        const image = document.createElement("img");
        image.className = "room-photo";
        image.loading = "lazy";
        image.width = 900;
        image.height = 600;
        showRoomPhoto(image, photo);
        item.append(image);
      }
      const details = document.createElement("div");
      details.className = "room-details";
      details.append(name, capacity, button);
      item.append(details);
      return item;
    }));
    roomStatus.textContent = data.length ? "" : "Aucune chambre dans le catalogue.";
  } catch (error) {
    if (version === sessionVersion) roomStatus.textContent = error.message;
  }
}

function showBookings(id, entries, emptyLabel) {
  const items = entries.map((entry) => {
    const item = document.createElement("li");
    const name = document.createElement("strong");
    const time = document.createElement("span");
    name.textContent = entry.room_name;
    time.textContent = bookingTime.formatRange(new Date(entry.start), new Date(entry.end));
    item.append(name, time);
    return item;
  });
  if (!items.length) {
    const empty = document.createElement("li");
    empty.textContent = emptyLabel;
    items.push(empty);
  }
  document.querySelector(id).replaceChildren(...items);
}

async function loadHistory(version) {
  historyStatus.textContent = "Chargement des réservations…";
  try {
    const data = await request("/reservations");
    if (version !== sessionVersion) return;
    showBookings("#upcoming", data.upcoming, "Aucune réservation à venir.");
    showBookings("#past", data.past, "Aucune réservation passée.");
    historyPanel.hidden = false;
    historyStatus.textContent = "";
  } catch (error) {
    if (version === sessionVersion) historyStatus.textContent = error.message;
  }
}

async function runBooking(action) {
  const version = sessionVersion;
  controls.disabled = true;
  logout.disabled = true;
  rooms.querySelectorAll("button").forEach((button) => { button.disabled = true; });
  try {
    await action(version);
  } catch (error) {
    if (error.status === 401) {
      account.dispatchEvent(new Event("session-ended"));
      show(login, "Connexion");
      message("Ta session a expiré. Reconnecte-toi pour continuer.", true);
    } else {
      slotStatus.textContent = error.message;
    }
  } finally {
    controls.disabled = false;
    logout.disabled = false;
    rooms.querySelectorAll("button").forEach((button) => { button.disabled = false; });
  }
}

booking.addEventListener("input", resetSlot);
booking.addEventListener("submit", (event) => {
  event.preventDefault();
  resetSlot();
  const start = new Date(date.value + "T" + hour.value + ":00");
  if (!(start > new Date()) || start.getHours() !== Number(hour.value)) {
    slotStatus.textContent = "Choisis une heure valide et à venir.";
    return;
  }
  runBooking(async () => {
    const selection = { room_id: selectedRoom.id, start: start.toISOString() };
    const path = "/rooms/" + encodeURIComponent(selection.room_id) + "/availability";
    const result = await request(path + "?" + new URLSearchParams({ start: selection.start }));
    if (result.available) {
      verifiedSlot = selection;
      confirmBooking.hidden = false;
      slotStatus.textContent = "Créneau libre. Confirme pour le réserver.";
    } else {
      slotStatus.textContent = "Ce créneau est déjà réservé. Choisis une autre heure.";
    }
  });
});

confirmBooking.addEventListener("click", () => {
  const selection = verifiedSlot;
  if (!selection) return;
  resetSlot();
  runBooking(async (version) => {
    await request("/reservations", "POST", selection);
    slotStatus.textContent = "Réservation confirmée.";
    await loadHistory(version);
  });
});

account.addEventListener("session-started", () => {
  sessionVersion += 1;
  loadRooms(sessionVersion);
  loadHistory(sessionVersion);
});

account.addEventListener("session-ended", () => {
  sessionVersion += 1;
  selectedRoom = undefined;
  resetSlot();
  booking.reset();
  showRoomPhoto(bookingPhoto);
  booking.hidden = true;
  rooms.replaceChildren();
  historyPanel.hidden = true;
  document.querySelector("#upcoming").replaceChildren();
  document.querySelector("#past").replaceChildren();
});
