#!/usr/bin/env python3
"""Exercise patched Omarchy Lua configs; pass the exact patched source root.

This is a configuration control, not installed-session or scanout acceptance.
"""

import json
from pathlib import Path
import subprocess
import sys


root = Path(sys.argv[1]).resolve(strict=True)
policies = (None, "", "efifb_drm\n", "efifb_drm", "efifb_drm\nother\n",
            "amdgpu\n", "1\n")
count = 0
for name in ("default/hypr/software-rendering.lua", "default/sddm/hyprland.lua"):
    for policy in policies:
        for software in (False, True):
            case = f"{name}: {policy!r}, software={software}"
            lua = """
local source, policy, expected, software, greeter = ...
local configs, closed, opened, animations = {}, 0, 0, 0
io.open = function(path, mode)
  if path == "/etc/vconsole.conf" then return nil end
  assert(path == "/var/run/daemonarchy-graphics.full-redraw")
  assert(mode == "r")
  opened = opened + 1
  if policy == false then return nil end
  return {
    read = function(_, format) assert(format == "*a"); return policy end,
    close = function() closed = closed + 1 end,
  }
end
hl = {config = function(value) configs[#configs + 1] = value end}
o = {software_rendering_defaults = function() return software end}
package.preload["default.hypr.toggles.no-animations"] = function()
  animations = animations + 1
  return true
end
assert(loadfile(source))()
assert(opened == 1)
assert(closed == (policy == false and 0 or 1))
local damage, ecosystem, input = 0, false, false
for _, config in ipairs(configs) do
  if config.debug then
    assert(config.debug.damage_tracking == 1)
    damage = damage + 1
  end
  if config.ecosystem then
    assert(config.ecosystem.no_update_news == true)
    assert(config.ecosystem.no_donation_nag == true)
    ecosystem = true
  end
  if config.input then
    assert(config.input.kb_layout == "us")
    input = true
  end
end
assert(damage == (expected and 1 or 0))
assert(animations == ((software and not greeter) and 1 or 0))
assert(ecosystem == greeter and input == greeter)
"""
            args = (
                json.dumps(str(root / name)),
                "false" if policy is None else json.dumps(policy),
                str(policy == "efifb_drm\n").lower(),
                str(software).lower(),
                str("sddm" in name).lower(),
            )
            program = "local run = function(...)\n" + lua + "\nend\nrun(" + ",".join(args) + ")\n"
            result = subprocess.run(["lua", "-"], input=program, text=True,
                                    capture_output=True, timeout=10)
            if result.returncode:
                raise SystemExit(case + "\n" + result.stdout + result.stderr)
            count += 1
print(f"PASS: {count} patched greeter/user policy cases; native acceptance pending")
