--- default/sddm/hyprland.lua.orig
+++ default/sddm/hyprland.lua
@@ -67,7 +67,25 @@
   kb_options = "grp:alts_toggle"
 end

+-- daemonarchy_graphics publishes this only after fixed EFI DRM validation.
+-- Keep the SDDM and user-session policy in sync; full redraw avoids scanout
+-- blanking when the software-rendered pointer moves on the Pi4 EFI display.
+local redraw_policy = io.open("/var/run/daemonarchy-graphics.full-redraw", "r")
+if redraw_policy then
+  local driver = redraw_policy:read("*a")
+  redraw_policy:close()
+  if driver == "efifb_drm\n" then
+    hl.config({ debug = { damage_tracking = 1 } })
+  end
+end
+
 hl.config({
+  -- The greeter must show authentication, never compositor update prompts.
+  ecosystem = {
+    no_update_news = true,
+    no_donation_nag = true,
+  },
+
   input = {
     kb_layout = kb_layout,
     kb_variant = kb_variant,
