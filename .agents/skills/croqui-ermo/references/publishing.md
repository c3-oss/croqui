# The public page

The page is the game for one person, as plain files: <https://c3-oss.github.io/croqui/2026-12-24-ermo/>.
It lies in two places. *As plain files* in `design/TECH.md` has the format.

| Part | Host | Written by |
| --- | --- | --- |
| Page, program, worker, `files.json` | GitHub Pages | `make site`, run by `.github/workflows/pages.yml` after a push |
| Pictures, sounds, maps | A static host on Cloudflare, `cdn/wrangler.jsonc` | `make assets`, then an upload by the owner of the account |

The address of the second host is `ERMO_ASSETS` in the workflow. Every file there
has a mark of its content in its name, so old and new versions lie side by side.

## Try it here

```sh
make serve        # builds, then serves http://127.0.0.1:4242/2026-12-24-ermo/ as GitHub Pages does
make play         # plays it in Chrome, beside the game with a server
```

`node check/host.mjs [port]` serves what is in `.build/site` without a build.
`make site` without `ASSETS` puts pictures, sounds and maps into the same folder.

## Publish a change

Code alone needs only the push. After a change of pictures, sounds or maps the
upload comes first:

```sh
make assets ASSETS=<the address in ERMO_ASSETS>
npx wrangler@4.177.0 deploy --config cdn/wrangler.jsonc
```

Then push. Uploading and pushing publish the work: do them when the owner asks for
them, and prepare the rest.

Two mistakes cost most:

- **`make assets` without `ASSETS`** once something is online. The upload replaces
  everything at the address, and pages that are open lose their files. With the
  address, the files of the last two versions come along.
- **A push before the upload.** `make site` ends with an error while a file is missing
  at the address, and with it the whole Pages workflow, for the other works too.
  What is online stays as it is.
