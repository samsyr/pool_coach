# Help wanted · Interested in using Pool Coach?

**Would you use Pool Coach in a lesson, at your club or during solo practice?**
[Share a drill or coaching problem](https://github.com/samsyr/pool_coach/issues/new)
you'd like to explore. A description of one shot is enough. You don't need to
write code or share video.

## Why coaching and progress tracking?

You pot the ball ten times in a row. How often do you leave yourself a good
angle on the next shot?

That second question is where Pool Coach looks especially promising. A player
and coach could agree on the intended cue ball route before a shot, then use
the recorded positions to review what happened. Repeating the same drill over
several sessions would give them a way to see whether practice is paying off.

For amateurs and professionals alike, sound fundamentals mean being able to
repeat a result. A beginner might work on stopping the cue ball after a
straight pot. An experienced player might work on landing on the right side of
a narrow position zone. The same kind of feedback could help both.

## What players and coaches could learn

- **Build fundamentals.** Use stop, follow and draw shots to see how reliably
  the cue ball stops, rolls forward or comes back to a chosen spot.
- **Improve position play.** Compare the planned route with the actual path.
  Check whether the final position leaves the intended angle for the next ball.
- **Spot recurring errors.** Across repeated attempts, look for a consistent
  tendency to finish short, run long or drift to one side.
- **Choose the next drill.** A tight group beyond the target suggests working
  on distance control. A wide spread calls for a closer look at consistency.
- **Track progress.** Repeat a drill under comparable conditions and compare
  the share of shots that reach the target, the typical miss distance and the
  spread of finishing positions.
- **Review a lesson together.** Pick two attempts, overlay their paths and
  discuss where they diverged. The player can take a specific practice goal
  into the next session.

## One shot, just coordinates

One proposed practice mode would capture a single shot without starting a
game. For each frame, it would keep only the center coordinates of each
tracked ball, grouped by track ID and ordered by frame. That would let a
coach and player revisit the shot without storing the original video.

From the same sequence of positions, a viewer could draw a static shot
diagram, animate the shot on a virtual table or let the player step through
a cushion contact. Combining multiple attempts could produce route overlays
or a heat map of where the cue ball finishes. Accurate replay timing would
also require the source frame rate or timestamps.

### A drill to try

1. Set up a repeatable cut shot and mark a target zone for the cue ball that
   leaves a comfortable angle on the next ball.
2. Play ten attempts from the same starting positions. Record pots and
   successful leaves separately.
3. Plot the cue ball's finishing positions. If eight shots are potted but
   only three leave the intended angle, look at where the other five finish.
4. Choose one adjustment with your coach. Repeat the drill next week with
   the same target and compare the two groups.

A virtual coach could flag a pattern such as repeatedly running past the
target. Ball positions alone cannot establish whether stance, alignment,
stroke mechanics or another factor caused it.

## What works today?

The [current prototype](../README.md#run-the-demo) tracks balls in overhead
video and draws motion trails. During an active Speed Pool game, it saves
completed shots as JSON with image coordinates, track IDs, timestamps and
detection details. The recorder saves no video.

Standalone drill capture, coordinate-only export, automatic cue ball
identification, visual comparisons and coaching feedback are proposed features.
Comparing different camera setups will require table calibration. Fast shots
can also cause [gaps in tracking](https://github.com/samsyr/pool_coach/issues/1).

## How to get involved

- **Players and coaches:** Which drill would you try first? What counts as a
  successful attempt, and what would you want to see after ten shots?
- **Clubs and testers:** Tell us about your table size, camera position and
  lighting, especially if you can test on a full-size table.
- **Developers:** Help improve fast-ball tracking, map image coordinates to
  the table or build a shot viewer from the existing JSON recordings.

[Open a GitHub issue](https://github.com/samsyr/pool_coach/issues/new) or
[join an existing discussion](https://github.com/samsyr/pool_coach/issues).
Please share footage only if you have permission to publish it.
