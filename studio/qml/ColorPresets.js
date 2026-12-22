.pragma library
// Preset di colore con nome: stessa logica di presets_color.py (lì ci sono i test).
var NAMES = ["accento", "rosso", "pesca", "giallo", "verde", "salvia", "azzurro", "blu", "lilla", "rosa", "bianco"]
var LABELS = { accento: "Accento", rosso: "Rosso", pesca: "Pesca", giallo: "Giallo", verde: "Verde", salvia: "Salvia",
               azzurro: "Azzurro", blu: "Blu", lilla: "Lilla", rosa: "Rosa", bianco: "Bianco" }
var TINTS = { rosso: "#f38ba8", pesca: "#fab387", giallo: "#f9e2af", verde: "#a6e3a1", salvia: "#a9c5a0",
              azzurro: "#89dceb", blu: "#89b4fa", lilla: "#cba6f7", rosa: "#f5c2e7", bianco: "#cdd6f4" }
var DARK_BASE = "#11111b"
var DARK_MIX = 0.14

function rgb(c) { c = String(c).replace("#", ""); c = c.slice(-6); return [0, 2, 4].map(i => parseInt(c.substr(i, 2), 16)) }
function luminance(c) { const x = rgb(c); return (0.2126 * x[0] + 0.7152 * x[1] + 0.0722 * x[2]) / 255 }
function hex2(n) { return ("0" + Math.round(n).toString(16)).slice(-2) }

function presetColor(name, current, dark, accent) {
    let x = rgb(name === "accento" ? String(accent) : TINTS[name])
    if (dark) { const k = rgb(DARK_BASE); x = x.map((v, i) => k[i] + (v - k[i]) * DARK_MIX) }
    const cur = String(current)
    return "#" + (cur.length === 9 ? cur.substr(1, 2) : "") + x.map(hex2).join("")
}
