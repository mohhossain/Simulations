# Simulations

A computational science media lab. Every experiment runs actual mathematical code and renders the results as vertical video. No fabricated outcomes.

## Run locally

Python 3.12, FFmpeg and a DejaVu Sans font are required.

    python -m pip install -r requirements.txt
    python -m unittest discover -s tests -v
    python render.py pendulum --output output/pendulum.mp4
    python render.py monte_carlo_pi --output output/pi.mp4
    python render.py three_body --output output/three_body.mp4

Each export is a silent 1080x1920, 30fps H.264 MP4 by default, with a result JSON file. Lower resolution previews are supported. Each experiment has its own folder and deterministic model.

## Editorial and operations

Initial slate: double pendulum sensitivity, Monte Carlo estimation of pi, Newtonian figure-eight three-body orbit. Explain assumptions and distinguish models from real-world predictions. Never invent a result or guarantee reach. Target three original daily videos across three channels after production QA and authorized publishing tests. 500k views is an experimental target, not a guarantee.

The GitHub workflow tests models and produces previews. Publishing and daily agent execution are deliberately disabled until account setup, API authorization, production video QA, budget limits and an end-to-end trial have passed. No secrets or personal information in this public repository. Use encrypted secrets or supported OAuth flows for future publisher configuration. No paid services without owner approval.
