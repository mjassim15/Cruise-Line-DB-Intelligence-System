# Method 1 pilot presentation

The review presentation is available at `/presentation` while the local app is
running. It is generated from the local audit store on each page load, so it
reflects newly completed runs without a separate export step.

It toggles between the three locked models, shows each fixed question and the
recorded database result, and applies a transparent answer-key check. Missing
pilot runs remain marked `not run`; failed or incomplete results are not called
correct.
