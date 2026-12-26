// Decodes pictures beside the page, with the same program.
import start, { ermo_pictures } from "./ermo.js"

let on
onmessage = ({ data }) => {
    if (data.length === 1) { on = start({ module_or_path: data[0] }); return }
    on.then(() => {
        let out
        try { out = ermo_pictures(...data) } catch (why) { out = [String(why)] }
        postMessage(out, out.slice(1).map((v) => v.buffer))
    }, () => postMessage(null))
}
