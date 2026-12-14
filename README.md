# cc-mod-ferro

<img src="preview/ball-sit.svg" width="100%" alt="Ferro, a pixel-art Norwich Terrier, chasing an orange ball across a scrolling meadow, then sitting down to look at you">

A Claude Code mod for the Code tab of Claude Desktop. When Claude works on a turn for longer than 20 seconds, a band opens above the prompt and Ferro, a Norwich Terrier, runs across a pixel-art meadow. When the turn ends, the band disappears. The scene itself is not interactive, so there is nothing to miss when you are not looking; the band's close button sends her away for the rest of the turn, and the next turn brings her back.

## What Ferro does

Every turn picks a meadow, a program for the run and whether she chases a ball, all at random. A program is a run with a moment every 6 to 12 seconds, the first one too. In about three moments of ten nothing happens and she just runs on; in the rest she sits, sniffs, drinks, looks around, listens, eats a piece of bread or poops, never the same thing twice in a row; she poops at most once, and never in the first minute of the run, because the band starts the program from its beginning every time a conversation is opened. The scenes below have one stop each, 9 seconds in.

On the way she runs past things on the meadow, behind her or in front of her: a rock, a tuft of grass, a bush, a beach ball, a knight's helmet, a sword stuck in the ground, a tree stump, toadstools, a signpost, and more rarely a garden gnome, a bonfire with a sword in it, a sword in a stone and a cluster of magic ore. About every 10 seconds of running something comes in from the right, picked anew on every turn by its chance, and a few are rare easter eggs (a landed spaceship now and then). She does not react to them, so nothing out there is something she would chase. The library is `assets/props.json`, one line per prop.

**Sits down and looks at you** (the first stop in a fifth of the programs; a short turn sees only that one). She brakes, sits, turns her head to you, blinks, tilts her head, turns back, gets up on all fours and sets off from where she stood.

<img src="preview/sit.svg" width="100%" alt="Ferro sits down on the meadow and looks at you">

**Sniffs a spot** (the first stop in a fifth). She slows down with her head lowering, pushes her nose into the grass a few times, lifts her head and runs on.

<img src="preview/sniff.svg" width="100%" alt="Ferro stops and sniffs a spot on the meadow">

**Drinks from her bowl** (the first stop in a tenth). A red bowl comes in with the grass, she slows down with her head lowering and laps the water while drops splash out beside the bowl, then lifts her head and runs on.

<img src="preview/drink.svg" width="100%" alt="Ferro runs to a red water bowl on the meadow and laps the water">

**Looks around** (the first stop in a fifth). She stops, turns her head to you, looks back over her shoulder, turns forward again and runs on.

<img src="preview/look.svg" width="100%" alt="Ferro stops on the meadow and looks around">

**Listens** (the first stop in a fifth). She stops, lifts her head with her ears pricked, tilts it and runs on.

<img src="preview/listen.svg" width="100%" alt="Ferro stops on the meadow and listens with her ears pricked">

**Eats a piece of bread** (the first stop in a tenth), as the real Ferro does on a walk. A piece of bread comes in with the grass, she slows down, sniffs it, picks it up, chews and licks her lips.

<img src="preview/bread.svg" width="100%" alt="Ferro finds a piece of bread on the meadow and eats it">

**Poops while walking** (never in the first minute of the run; after it, as likely as sitting), the way the real Ferro does: hunched, walking slowly forward, leaving a row of droppings that scrolls away with the grass.

<img src="preview/run.svg" width="100%" alt="Ferro poops while walking across the meadow">

**Poops in one spot** (not in the first minute either; half as likely as pooping while walking), the rare way.

<img src="preview/autumn-run-still.svg" width="100%" alt="Ferro stops and poops in one spot on the autumn meadow">

**Chases an orange ball** (a third of the turns, on top of the above). The ball bounces ahead of her; at every stop it rolls on and waits on the grass until she reaches it, then pops up again.

<img src="preview/autumn-ball-run.svg" width="100%" alt="Ferro chases an orange ball across the autumn meadow">

**Falls asleep** after 5 minutes. She lies down and breathes, and z's rise above her head.

<img src="preview/autumn-sleep.svg" width="100%" alt="Ferro asleep on the autumn meadow">

**The meadow** is summer, autumn or winter, in three layers (clouds, hills with trees, grass) that scroll at different speeds.

<img src="preview/winter-sit.svg" width="100%" alt="Ferro sits down on the winter meadow">

## How it is built

**Art.** ChatGPT drew the frames (run, poop, sleep and sit as 6-frame strips, the hunched walk as a 4-frame strip with three droppings, lapping as a 4-frame strip with the bowl and the drops, standing still and eating bread as 6-frame strips, the bread also on its own, all on a magenta background) and the three meadows. `tools/build.py` turns them into real pixel art: it cuts the frames, removes the magenta, snaps them to a true pixel grid, maps every pixel to a frozen 22-colour palette (`assets/palette.json`, plus three reserved shades for the tongue and one colour for the eye highlight), cleans the outline, keeps one highlight in each eye and aligns the frames on the ground line and on the ear, or on the front paws where the head turns. Where she stands still and only her head moves, ChatGPT kept her body, so those frames are used as drawn, each laid on one frame by the silhouette of her hindquarters. ChatGPT drew some strips at a different scale than asked, so each strip has its own factor that gives Ferro the same head size everywhere. The sleeping breath and the blink while she sits are derived in code from one frame, so the pose never jumps, and when she gets up from sitting she stands in the standing frame of the poop strip. ChatGPT redrew her whole body in every lapping frame, so the lapping keeps one body and one bowl and takes only the head and the tongue from each frame; the bowl and the water get colours of their own. The orange ball is drawn in code. Each meadow is split into its three layers, and the clouds get their own small palette so their light-blue shading survives. Colours the meadow palette misses by far get extra slots, which keeps the brown trunks of the winter trees brown.

<img src="assets/ref/ferro-ref.png" width="100%" alt="Reference sheet for ChatGPT: Ferro standing, running and facing the viewer, the palette and every frame of every animation">

The reference sheet above goes into every ChatGPT request for new frames, so new drawings keep the same Ferro. The instructions and the prompts that produced each strip are in `assets/ref/chatgpt-project.md`.

**Props.** ChatGPT drew the props as sheets of several objects. `tools/props.py` cuts each object on ChatGPT's own pixel grid, one pixel per ChatGPT pixel, and never scales it: scaled to a set size, detail broke into stray dots. Each object gets a small palette of its own; on the meadow objects a few extra colours keep parts too small for that palette, like the blue gem on the sword in the stone. A new sheet is asked for with its measures (a pixel grid over the whole image and a size for each object, also as a template image), and a sheet that comes back off them is rejected and drawn again, not repaired. Sheets that came without measures go in only after a look next to Ferro at band size.

**Rendering.** The Desktop band can draw an `Svg` element. Every frame and background layer is a small indexed-colour PNG in an `<image>` (data URI), defined once in `<defs>` and placed with `<use>`; `image-rendering="pixelated"` keeps the pixels sharp at 2x. The band renders `<image>` only when the `Svg` is drawn as an image, not in the sandboxed frame (`isInteractive`), so the mod draws it as an image. Until version 0.7.2 every frame was converted to vector strokes (one `<path>` per colour, one stroke per horizontal run of pixels), about six times the size. All animation is SMIL inside the SVG, so the mod draws the scene once and the browser engine animates it. `tools/scene.py` puts a run together from its stops (each kind of stop is one function that says which frames show when and how far the ground moves), draws ten programs per meadow with a fixed seed, since SMIL has no randomness, and writes them with the sleeping scene into one module per meadow (`plugin/hooks/scene-<meadow>.ts`, each under the 1 MiB the hooks loader reads) and `preview/`.

**Constraints that shaped it.** The facts about Claude Code and the Desktop band behind them, with the build and the date they were last checked, are in [`docs/desktop-band.md`](docs/desktop-band.md).
- The `Svg` element accepts at most 131,072 characters. A run is a head every program of a meadow shares (the meadow and every frame of every stop, about 57k) and the program's own timeline; the largest program with the ball is about 120k (winter), and the sleeping scene about 18k. The props a turn picks go in on top; should a run go over, the mod leaves out the last ones, which in a simulation of 20,000 turns per meadow happened in about 0.1% of the summer and autumn turns and 1.1% of the winter ones (its drawings are a little larger), a few props each, near the end of a run. As vector strokes a scene with a single stop was 85k to 118k, and winter with the ball came within 117 characters of the limit, so until the PNG frames each kind of stop was a scene of its own and a turn had one kind.
- The ball is a separate piece of SVG the mod inserts into the plain program, so no program is stored twice.
- The loop is seamless: in one loop the ground travels a whole multiple of 20 meadow widths and the hills, at 0.35 of the ground speed, a whole multiple of 7. The run lasts at most 280 seconds before she falls asleep, so a program's stops fill those 280 seconds and a turn never sees the loop start again.
- ChatGPT returned the gallop frames out of phase order, which made Ferro look like she was running backwards. The real order is `[4, 3, 2, 5, 0]`.

**The mod.** `plugin/hooks/register.tsx` starts its timers on `turn.start` (20 s to run, 5 min to sleep) and picks the turn's meadow, program (one of ten) and ball (one in three), keeping all of it in `$.state`. The timers are cleared on the main turn's `turn.complete`. The band is drawn with a `ui.render` hook on `AbovePrompt`, only on the desktop surface. Ferro is only a pastime, so she gives the band up to any other mod that has something to show there (the files a delete prompt is about, for one): the hook asks the plugins beneath first and draws only when the band would otherwise be empty. The band starts a scene from its first frame whenever it draws it anew, as when a conversation is opened again, so once Ferro has lain down the hook swaps in a sleeping scene without lying down, which starts where the first one is at that moment; otherwise she would lie down again every time the conversation is opened.

## Install

```bash
claude plugin marketplace add <path-to-this-repo>
claude plugin install cc-mod-ferro@cc-mod-ferro --scope user
```

Function hooks of installed plugins may need `"CLAUDE_CODE_ENABLE_FUNCTION_HOOKS": "1"` in the `env` block of `~/.claude/settings.json`. It works only in the Code tab of Claude Desktop: the band above the prompt exists only there and in the terminal, and the terminal has no `Svg` element.

Check and test: `claude plugin validate ./plugin` and `claude plugin test ./plugin`.
