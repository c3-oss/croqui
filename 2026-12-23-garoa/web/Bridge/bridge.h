// What the page does for the city. The other side is in page/gl.js, page/sound.js and page/garoa.js.
#include <stdint.h>

#define PAGE(name) __attribute__((import_module("page"), import_name(#name))) extern

// WebGL. Everything it holds goes by a number.
PAGE(gl_constants) void gl_constants(const char *text, int length);
PAGE(gl_buffer) int gl_buffer(const void *bytes, int length);
PAGE(gl_fill) void gl_fill(int buffer, const void *bytes, int length);
PAGE(gl_texture) int gl_texture(int format, int kind, int width, int height, int depth, int levels);
PAGE(gl_replace) void gl_replace(int texture, int level, int slice, int width, int height, int depth, const void *bytes, int length);
PAGE(gl_mipmaps) void gl_mipmaps(int texture);
PAGE(gl_drop) void gl_drop(int thing);
PAGE(gl_pipeline) int gl_pipeline(const char *vertex, int vertexLength, const char *fragment, int fragmentLength, int art, int add, int screen);
// Clears the attachments with 1, keeps them with 2, and with 0 it does neither.
PAGE(gl_begin) void gl_begin(const int32_t *attachments, int clears, const float *colors);
PAGE(gl_end) void gl_end(void);
PAGE(gl_use) void gl_use(int pipeline);
PAGE(gl_depth) void gl_depth(int write);
PAGE(gl_cull) void gl_cull(int back);
PAGE(gl_bias) void gl_bias(float slope, float limit);
PAGE(gl_uniform) void gl_uniform(int index, const void *bytes, int length);
PAGE(gl_bind) void gl_bind(int index, int texture);
PAGE(gl_stream) void gl_stream(int index, int buffer, int offset);
PAGE(gl_draw) void gl_draw(int strip, int count, int instances);
PAGE(gl_indexed) void gl_indexed(int count, int buffer, int offset, int instances);

// Signs and title. The page draws them and `page_ink` hands over the last one, a word of 0xAARRGGBB for each pixel.
PAGE(page_sign) void page_sign(const char *name, int nameLength, const char *note, int noteLength, float unit, int32_t *size);
PAGE(page_strokes) void page_strokes(const float *points, const int32_t *counts, int strokes, float line, int width, int height, int hard);
PAGE(page_ink) void page_ink(uint32_t *pixels);

// The view and its controls. Positions count pixels of the interface.
PAGE(page_size) void page_size(int width, int height);
PAGE(page_panel) void page_panel(const char *name, int length, const uint32_t *pixels, int width, int height, int x, int y);
PAGE(page_clear) void page_clear(const char *name, int length);
PAGE(page_pointer) void page_pointer(const uint32_t *pixels, int width, int height, int x, int y);
PAGE(page_keep) void page_keep(const char *key, int length, float value);
PAGE(page_full) void page_full(void);
PAGE(page_record) void page_record(int on);

// Loops of a style: music, day, night and rain.
PAGE(sound_play) void sound_play(int style, int rain);
PAGE(sound_drop) void sound_drop(int style);
PAGE(sound_levels) void sound_levels(int style, const float *levels);
PAGE(sound_tick) void sound_tick(const float *samples, int count, float level);
