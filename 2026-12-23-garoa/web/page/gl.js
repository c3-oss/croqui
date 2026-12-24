// The part of Metal that the renderer asks for, on WebGL 2. Shims/Metal.swift calls it.

const FORMATS = {
    rgba8: ["RGBA8", "RGBA", "UNSIGNED_BYTE"],
    rgba16f: ["RGBA16F", "RGBA", "HALF_FLOAT"],
    rg32f: ["RG32F", "RG", "FLOAT"],
    depth32f: ["DEPTH_COMPONENT32F", "DEPTH_COMPONENT", "FLOAT"],
    r16f: ["R16F", "RED", "HALF_FLOAT"],
}
const ORDER = Object.keys(FORMATS)

// Where each shader finds its textures and how it reads them: name, index in Metal, sampler.
const INPUTS = {
    surfaceFS: [["shadows", 0, "shadow"], ["heights", 1, "smooth"], ["lamps", 2, "smooth"], ["noise", 3, "repeat"], ["sheet", 4, "tiled"], ["sprites", 4, "sprited"], ["shine", 5, "tiled"]],
    occlusionFS: [["depth", 0], ["normals", 1]],
    mirrorFS: [["scene", 0, "smooth"], ["normals", 1], ["depth", 2]],
    bounceFS: [["scene", 0, "mips"], ["normals", 1], ["depth", 2]],
    compositeFS: [["scene", 0], ["normals", 1], ["depth", 2], ["occlusion", 3], ["mirror", 4, "smooth"], ["bounce", 5], ["albedo", 6]],
    downFS: [["source", 0, "smooth"]],
    upFS: [["source", 0, "smooth"], ["base", 1, "smooth"]],
    blocksFS: [["scene", 0]],
    reduceFS: [["scene", 0], ["bloom", 1, "smooth"], ["cube", 2], ["blocks", 3], ["normals", 4]],
    screenFS: [["picture", 0], ["near", 1, "smooth"], ["wide", 2, "smooth"], ["older", 3], ["olderNear", 4, "smooth"], ["olderWide", 5, "smooth"], ["caption", 6], ["cube", 7]],
    finishFS: [["scene", 0, "smooth"], ["bloom", 1, "smooth"], ["caption", 2, "smooth"]],
}
const BLOCKS = { Frame: 1, Placing: 2, Guises: 3, Covers: 4 }

/// Splits the shader file into stages. A stage names the pieces it builds on.
function stages(text) {
    const found = {}
    for (const piece of text.split(/^#pragma stage /m).slice(1)) {
        const end = piece.indexOf("\n")
        const [name, base] = piece.slice(0, end).trim().split(" ")
        found[name] = { base, body: piece.slice(end + 1) }
    }
    return (name) => {
        let body = ""
        for (let at = name; at; at = found[at].base) body = found[at].body + body
        return found.common.body + body
    }
}

export function makeGL(canvas, shaders, memory) {
    const gl = canvas.getContext("webgl2", { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: "high-performance" })
    if (!gl) return null
    if (!gl.getExtension("EXT_color_buffer_float")) return null
    gl.getExtension("OES_texture_float_linear")
    const parallel = gl.getExtension("KHR_parallel_shader_compile")
    const clamped = gl.getExtension("EXT_polygon_offset_clamp")
    const source = stages(shaders)
    const samples = Math.min(4, ...["RGBA8", "RGBA16F", "DEPTH_COMPONENT32F"].map((format) => Math.max(0, ...gl.getInternalformatParameter(gl.RENDERBUFFER, gl[format], gl.SAMPLES))))

    const bytes = (at, length) => new Uint8Array(memory().buffer, at, length)
    const text = (at, length) => new TextDecoder().decode(bytes(at, length))

    // Everything the city holds, by number.
    const held = new Map()
    let last = 0
    const hold = (thing) => (held.set(++last, thing), last)

    // MARK: Buffers and textures

    const samplers = {}
    const sampler = (name, min, mag, wrap, compare) => {
        const s = gl.createSampler()
        gl.samplerParameteri(s, gl.TEXTURE_MIN_FILTER, gl[min])
        gl.samplerParameteri(s, gl.TEXTURE_MAG_FILTER, gl[mag])
        for (const axis of ["S", "T", "R"]) gl.samplerParameteri(s, gl["TEXTURE_WRAP_" + axis], gl[wrap])
        if (compare) {
            gl.samplerParameteri(s, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE)
            gl.samplerParameteri(s, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL)
        }
        samplers[name] = s
    }
    sampler("point", "NEAREST", "NEAREST", "CLAMP_TO_EDGE")
    sampler("smooth", "LINEAR", "LINEAR", "CLAMP_TO_EDGE")
    sampler("repeat", "LINEAR_MIPMAP_LINEAR", "LINEAR", "REPEAT")
    sampler("mips", "LINEAR_MIPMAP_LINEAR", "LINEAR", "CLAMP_TO_EDGE")
    sampler("tiled", "LINEAR_MIPMAP_NEAREST", "NEAREST", "REPEAT")
    sampler("sprited", "NEAREST_MIPMAP_NEAREST", "NEAREST", "CLAMP_TO_EDGE")
    sampler("shadow", "LINEAR", "LINEAR", "CLAMP_TO_EDGE", true)

    // WebGL holds a buffer to its first use, vertices or indices, so the data waits here until then.
    const buffer = (at, length) => hold({ buffer: gl.createBuffer(), data: at ? bytes(at, length).slice() : null })

    function fill(id, at, length) {
        gl.bindBuffer(gl.ARRAY_BUFFER, held.get(id).buffer)
        gl.bufferData(gl.ARRAY_BUFFER, bytes(at, length), gl.STREAM_DRAW)
    }

    function attach(target, id) {
        const b = held.get(id)
        gl.bindBuffer(target, b.buffer)
        if (!b.data) return
        gl.bufferData(target, b.data, gl.STATIC_DRAW)
        b.data = null
    }

    /// Kinds: 0 flat, 1 multisampled, 2 array, 3 volume.
    function texture(format, kind, w, h, d, levels) {
        const [inside, layout, type] = FORMATS[ORDER[format]].map((name) => gl[name])
        const made = { w, h, d, kind, layout, type, depth: layout === gl.DEPTH_COMPONENT, frames: new Set() }
        if (kind === 1) {
            made.buffer = gl.createRenderbuffer()
            gl.bindRenderbuffer(gl.RENDERBUFFER, made.buffer)
            gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, inside, w, h)
        } else {
            made.target = kind === 2 ? gl.TEXTURE_2D_ARRAY : kind === 3 ? gl.TEXTURE_3D : gl.TEXTURE_2D
            made.texture = gl.createTexture()
            gl.activeTexture(gl.TEXTURE0 + 15)
            gl.bindTexture(made.target, made.texture)
            if (kind > 1) gl.texStorage3D(made.target, levels, inside, w, h, d)
            else gl.texStorage2D(made.target, levels, inside, w, h)
        }
        return hold(made)
    }

    function replace(id, level, slice, w, h, d, at, length) {
        const t = held.get(id)
        gl.activeTexture(gl.TEXTURE0 + 15)
        gl.bindTexture(t.target, t.texture)
        gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1)
        const data = t.type === gl.HALF_FLOAT ? new Uint16Array(memory().buffer, at, length / 2) : t.type === gl.FLOAT ? new Float32Array(memory().buffer, at, length / 4) : bytes(at, length)
        if (t.kind > 1) gl.texSubImage3D(t.target, level, 0, 0, slice, w, h, d, t.layout, t.type, data)
        else gl.texSubImage2D(t.target, level, 0, 0, w, h, t.layout, t.type, data)
    }

    function mipmaps(id) {
        const t = held.get(id)
        gl.activeTexture(gl.TEXTURE0 + 15)
        gl.bindTexture(t.target, t.texture)
        gl.generateMipmap(t.target)
    }

    function drop(id) {
        const t = held.get(id)
        held.delete(id)
        if (!t) return
        for (const key of t.frames ?? []) {
            gl.deleteFramebuffer(frames.get(key)?.made ?? null)
            frames.delete(key)
        }
        if (t.texture) gl.deleteTexture(t.texture)
        else if (t.target === undefined && t.kind === 1) gl.deleteRenderbuffer(t.buffer)
        else gl.deleteBuffer(t.buffer)
    }

    // MARK: Pipelines

    const compiled = new Map()
    const waiting = new Set()
    let constants = ""

    function compile(kind, name, art, screen) {
        const key = `${name} ${art} ${screen}`
        if (compiled.has(key)) return compiled.get(key)
        const shader = gl.createShader(kind)
        gl.shaderSource(shader, `#version 300 es\n${art ? "#define ART\n" : ""}${screen ? "#define SCREEN\n" : ""}const bool art = ${art};\n${constants}\n${source(name)}`)
        gl.compileShader(shader)
        compiled.set(key, shader)
        return shader
    }

    function pipeline(vs, vsLength, fs, fsLength, art, add, screen) {
        const [vertex, fragment] = [text(vs, vsLength), fsLength ? text(fs, fsLength) : "shadowFS"]
        const program = gl.createProgram()
        const pieces = [compile(gl.VERTEX_SHADER, vertex, !!art, !!screen), compile(gl.FRAGMENT_SHADER, fragment, !!art, !!screen)]
        pieces.forEach((piece) => gl.attachShader(program, piece))
        gl.linkProgram(program)
        const made = { program, pieces, add: !!add, name: fragment, units: null }
        waiting.add(made)
        return hold(made)
    }

    /// Checks a program once it is linked and tells it where its inputs are.
    function settle(made) {
        waiting.delete(made)
        if (!gl.getProgramParameter(made.program, gl.LINK_STATUS) && !gl.isContextLost()) {
            throw new Error(`${made.name}: ${made.pieces.map((piece) => gl.getShaderInfoLog(piece)).join("\n")}\n${gl.getProgramInfoLog(made.program)}`)
        }
        gl.useProgram(made.program)
        for (const [name, at] of Object.entries(BLOCKS)) {
            const block = gl.getUniformBlockIndex(made.program, name)
            if (block !== gl.INVALID_INDEX) gl.uniformBlockBinding(made.program, block, at)
        }
        made.units = []
        for (const [name, index, how = "point"] of INPUTS[made.name] ?? []) {
            const at = gl.getUniformLocation(made.program, name)
            if (!at) continue
            gl.uniform1i(at, made.units.length)
            made.units.push({ index, sampler: samplers[how] })
        }
    }

    /// Share of the shaders that are ready, without waiting for them.
    function readiness() {
        const total = waiting.size
        if (!total || !parallel) return 1
        let ready = 0
        for (const made of waiting) if (gl.getProgramParameter(made.program, parallel.COMPLETION_STATUS_KHR)) ready++
        return ready / total
    }

    // MARK: Passes

    const frames = new Map()
    let pass = null
    let current = null

    /// Framebuffer over a set of textures.
    function frame(colors, depth) {
        const key = `${colors} ${depth}`
        const ready = frames.get(key)
        if (ready) return ready
        const made = gl.createFramebuffer()
        gl.bindFramebuffer(gl.FRAMEBUFFER, made)
        const plug = (point, id) => {
            const t = held.get(id)
            t.frames.add(key)
            if (t.kind === 1) gl.framebufferRenderbuffer(gl.FRAMEBUFFER, point, gl.RENDERBUFFER, t.buffer)
            else gl.framebufferTexture2D(gl.FRAMEBUFFER, point, gl.TEXTURE_2D, t.texture, 0)
        }
        colors.forEach((id, i) => plug(gl.COLOR_ATTACHMENT0 + i, id))
        if (depth) plug(gl.DEPTH_ATTACHMENT, depth)
        const all = colors.map((_, i) => gl.COLOR_ATTACHMENT0 + i)
        gl.drawBuffers(all.length ? all : [gl.NONE])
        if (!colors.length) gl.readBuffer(gl.NONE)
        const state = gl.checkFramebufferStatus(gl.FRAMEBUFFER)
        if (state !== gl.FRAMEBUFFER_COMPLETE && !gl.isContextLost()) throw new Error(`framebuffer ${key}: ${state}`)
        const entry = { made, all, first: all.map((point, i) => (i ? gl.NONE : point)) }
        frames.set(key, entry)
        return entry
    }

    /// `list` holds four colours, their resolves, the depth and its resolve.
    function begin(list, clears, clear) {
        const ids = [...new Int32Array(memory().buffer, list, 10)]
        const colors = ids.slice(0, 4).filter(Boolean)
        const [depth, depthTo] = ids.slice(8)
        pass = { colors, resolves: ids.slice(4, 8), depth, depthTo, only: false }
        bound.clear()
        gl[depth ? "enable" : "disable"](gl.DEPTH_TEST)
        gl.depthFunc(gl.LEQUAL)
        cull(0)
        bias(0, 0)
        if (!colors.length && !depth) {
            gl.bindFramebuffer(gl.FRAMEBUFFER, null)
            gl.viewport(0, 0, gl.drawingBufferWidth, gl.drawingBufferHeight)
            return
        }
        pass.frame = frame(colors, depth)
        gl.bindFramebuffer(gl.FRAMEBUFFER, pass.frame.made)
        const size = held.get(colors[0] ?? depth)
        pass.size = size
        gl.viewport(0, 0, size.w, size.h)
        if (clears === 1) {
            const values = new Float32Array(memory().buffer, clear, 16)
            colors.forEach((_, i) => gl.clearBufferfv(gl.COLOR, i, values, i * 4))
            if (depth) {
                gl.depthMask(true)
                gl.clearBufferfv(gl.DEPTH, 0, [1])
            }
        } else if (!clears) gl.invalidateFramebuffer(gl.FRAMEBUFFER, pass.frame.all)
    }

    function end() {
        const { colors, resolves, depth, depthTo, frame: from, size } = pass
        if (from && (resolves.some(Boolean) || depthTo)) {
            narrow(false)
            const area = [0, 0, size.w, size.h, 0, 0, size.w, size.h]
            colors.forEach((_, i) => {
                const to = frame([resolves[i]], 0)
                gl.bindFramebuffer(gl.READ_FRAMEBUFFER, from.made)
                gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, to.made)
                gl.readBuffer(gl.COLOR_ATTACHMENT0 + i)
                gl.blitFramebuffer(...area, gl.COLOR_BUFFER_BIT, gl.NEAREST)
            })
            if (depthTo) {
                const to = frame([], depthTo)
                gl.bindFramebuffer(gl.READ_FRAMEBUFFER, from.made)
                gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, to.made)
                gl.blitFramebuffer(...area, gl.DEPTH_BUFFER_BIT, gl.NEAREST)
            }
            gl.invalidateFramebuffer(gl.READ_FRAMEBUFFER, [...from.all, ...(depth ? [gl.DEPTH_ATTACHMENT] : [])])
        }
        pass = null
    }

    /// Light pools add to the colour and leave the other pictures alone.
    function narrow(only) {
        if (!pass.frame || pass.only === only) return
        pass.only = only
        gl.drawBuffers(only ? pass.frame.first : pass.frame.all)
    }

    function use(id) {
        current = held.get(id)
        if (!current.units) settle(current)
        gl.useProgram(current.program)
        narrow(current.add)
        if (current.add) {
            gl.enable(gl.BLEND)
            gl.blendFuncSeparate(gl.ONE, gl.ONE, gl.ONE, gl.ZERO)
        } else gl.disable(gl.BLEND)
        bound.forEach((id, index) => bind(index, id))
    }

    const depthMask = (write) => gl.depthMask(!!write)

    function cull(back) {
        gl[back ? "enable" : "disable"](gl.CULL_FACE)
        // The picture is upside down, and so is the way outlines turn.
        gl.frontFace(gl.CW)
    }

    function bias(slope, limit) {
        gl[slope ? "enable" : "disable"](gl.POLYGON_OFFSET_FILL)
        if (clamped) clamped.polygonOffsetClampEXT(slope, 0, limit)
        else gl.polygonOffset(slope, 0)
    }

    // MARK: Inputs

    const uniforms = new Map()

    function uniform(index, at, length) {
        const now = bytes(at, length)
        let block = uniforms.get(index)
        if (block && block.last.length === length && block.last.every((x, i) => x === now[i])) return
        if (!block) uniforms.set(index, (block = { buffer: gl.createBuffer() }))
        block.last = now.slice()
        gl.bindBufferBase(gl.UNIFORM_BUFFER, index, block.buffer)
        // A block has to be as long as the shader says, even where the city sets only its first part.
        gl.bufferData(gl.UNIFORM_BUFFER, Math.max(length, 768), gl.STREAM_DRAW)
        gl.bufferSubData(gl.UNIFORM_BUFFER, 0, now)
    }

    const bound = new Map()

    function bind(index, id) {
        bound.set(index, id)
        const t = held.get(id)
        if (!t || !current?.units) return
        current.units.forEach((unit, i) => {
            if (unit.index !== index) return
            gl.activeTexture(gl.TEXTURE0 + i)
            gl.bindTexture(t.target, t.texture)
            gl.bindSampler(i, unit.sampler)
        })
    }

    const array = gl.createVertexArray()
    gl.bindVertexArray(array)
    const empty = gl.createVertexArray()

    /// Index 0 is a mesh, index 2 is a list of instances.
    function stream(index, id, offset) {
        gl.bindVertexArray(array)
        attach(gl.ARRAY_BUFFER, id)
        if (index === 0) {
            for (let i = 0; i < 5; i++) gl.enableVertexAttribArray(i)
            for (let i = 5; i < 8; i++) gl.disableVertexAttribArray(i)
            gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 32, offset)
            gl.vertexAttribPointer(1, 4, gl.BYTE, true, 32, offset + 12)
            gl.vertexAttribPointer(2, 4, gl.UNSIGNED_BYTE, true, 32, offset + 16)
            gl.vertexAttribPointer(3, 2, gl.FLOAT, false, 32, offset + 20)
            gl.vertexAttribIPointer(4, 4, gl.UNSIGNED_BYTE, 32, offset + 28)
        } else {
            for (let i = 0; i < 3; i++) {
                gl.enableVertexAttribArray(5 + i)
                gl.vertexAttribPointer(5 + i, 4, gl.FLOAT, false, 48, offset + i * 16)
                gl.vertexAttribDivisor(5 + i, 1)
            }
        }
    }

    /// Reads no mesh. Light pools are the only ones with instances.
    function draw(strip, count, instances) {
        if (instances) {
            gl.bindVertexArray(array)
            for (let i = 0; i < 5; i++) gl.disableVertexAttribArray(i)
            gl.drawArraysInstanced(strip ? gl.TRIANGLE_STRIP : gl.TRIANGLES, 0, count, instances)
        } else {
            gl.bindVertexArray(empty)
            gl.drawArrays(strip ? gl.TRIANGLE_STRIP : gl.TRIANGLES, 0, count)
        }
    }

    function indexed(count, id, offset, instances) {
        attach(gl.ELEMENT_ARRAY_BUFFER, id)
        if (instances) gl.drawElementsInstanced(gl.TRIANGLES, count, gl.UNSIGNED_INT, offset, instances)
        else gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_INT, offset)
    }

    return {
        gl,
        readiness,
        imports: {
            gl_constants: (at, length) => { constants = text(at, length) },
            gl_buffer: buffer, gl_fill: fill, gl_texture: texture, gl_replace: replace, gl_mipmaps: mipmaps, gl_drop: drop,
            gl_pipeline: pipeline, gl_begin: begin, gl_end: end, gl_use: use, gl_depth: depthMask, gl_cull: cull, gl_bias: bias,
            gl_uniform: uniform, gl_bind: bind, gl_stream: stream, gl_draw: draw, gl_indexed: indexed,
        },
    }
}
