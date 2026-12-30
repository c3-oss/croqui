# Working in croqui

The root README is the catalog. Each `YYYY-MM-DD-slug/` is a complete work.
Read its README first and run its commands from that directory. Each work
chooses its own tools, runtime and medium.

Keep the source, essential assets, build instructions and checks together.
A copy of one work should run independently of the checkout. Reusable
tooling can live at the root. Keep shared runtime components available to
each consumer through a local copy or a pinned, documented dependency.

Use English for the catalog and technical notes. Keep names, lyrics and
interface text in the language of the piece. Document what the work does
today. Keep comments local to surprising behavior.

## Skills

| Task | Guide |
| --- | --- |
| Start a piece or add its recording to the catalog | [croqui-add](.agents/skills/croqui-add/SKILL.md) |
| Verify a piece from a clean copy | [croqui-check](.agents/skills/croqui-check/SKILL.md) |
| Change perihelion's synthesis, shaders or playback | [croqui-perihelion](.agents/skills/croqui-perihelion/SKILL.md) |
| Compose or revise driving, hypnotic techno | [croqui-techno](.agents/skills/croqui-techno/SKILL.md) |
| Balance and verify synthesized music by measurement | [croqui-mix](.agents/skills/croqui-mix/SKILL.md) |
| Change, run, test or debug ermo | [croqui-ermo](.agents/skills/croqui-ermo/SKILL.md) |
| Add items, creatures, quests, talk or maps to ermo | [croqui-ermo-content](.agents/skills/croqui-ermo-content/SKILL.md) |
| Render 3D models to lit isometric sprites | [croqui-sprites](.agents/skills/croqui-sprites/SKILL.md) |
| Film a piece, cut it and check the file | [croqui-film](.agents/skills/croqui-film/SKILL.md) |

Edit skills in `.agents/skills/`. Codex reads this directory directly.
Claude Code follows the `.claude/skills` symlink to the same directory.

## Issues, pull requests and the board

Use the [`project-board`](.agents/skills/project-board/SKILL.md) skill when work
is asked for, found, started, blocked, handed over or finished. It has the
format of issues and pull requests, the labels and the cards on the board named
in `.github/board`. Merge only when the owner says so explicitly.

## Commits

Stage only the requested paths and split commits by purpose. Use
`type(scope): subject`, with the piece slug or collection area as the scope.
Keep builds, full renders and local settings in ignored paths. Use the
artist's recording link for published video.
