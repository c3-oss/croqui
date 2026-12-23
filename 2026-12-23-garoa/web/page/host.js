// Opens the module for the page and for the workers that make the music.

/// The few services of a system that Swift expects.
function system(memory) {
    const view = () => new DataView(memory().buffer)
    let line = ""
    return {
        fd_write(_, list, count, written) {
            const v = view()
            let total = 0
            for (let i = 0; i < count; i++) {
                const [at, length] = [v.getUint32(list + i * 8, true), v.getUint32(list + i * 8 + 4, true)]
                line += new TextDecoder().decode(new Uint8Array(memory().buffer, at, length))
                total += length
            }
            const lines = line.split("\n")
            line = lines.pop()
            for (const text of lines) if (text) console.error(text)
            v.setUint32(written, total, true)
            return 0
        },
        random_get(at, length) {
            const bytes = new Uint8Array(memory().buffer, at, length)
            for (let i = 0; i < length; i += 65536) crypto.getRandomValues(bytes.subarray(i, i + 65536))
            return 0
        },
        clock_time_get(_, __, at) {
            view().setBigUint64(at, BigInt(Math.round(performance.now() * 1e6)), true)
            return 0
        },
        environ_sizes_get(count, size) {
            view().setUint32(count, 0, true)
            view().setUint32(size, 0, true)
            return 0
        },
        args_sizes_get(count, size) { return this.environ_sizes_get(count, size) },
        proc_exit(code) { throw new Error(`exit ${code}`) },
    }
}

/// `page` holds what the city asks of the page. What it leaves out does nothing.
export async function open(module, page = {}) {
    let memory = null
    const services = system(() => memory)
    const imports = { page: {}, wasi_snapshot_preview1: {} }
    for (const { module: from, name } of WebAssembly.Module.imports(module)) {
        // 8 says that there are no files here.
        imports[from][name] = from === "page" ? page[name] ?? (() => 0) : services[name]?.bind(services) ?? (() => (name.startsWith("fd_") ? 8 : 0))
    }
    const { exports } = await WebAssembly.instantiate(module, imports)
    memory = exports.memory
    exports._initialize()
    return exports
}
