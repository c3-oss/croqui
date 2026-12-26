// Answers only when no file fits the address. Nobody may keep that answer, because the file can be there a moment later.
const headers = { "Access-Control-Allow-Origin": "*", "Cache-Control": "no-store", "Content-Type": "text/plain; charset=utf-8", "X-Content-Type-Options": "nosniff" }
export default { fetch: () => new Response("There is nothing here\n", { status: 404, headers }) }
