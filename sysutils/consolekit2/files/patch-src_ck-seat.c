--- src/ck-seat.c.orig
+++ src/ck-seat.c
@@ -367,7 +367,14 @@ dbus_activate_session (ConsoleKitSeat        *ckseat,
         g_debug ("Trying to activate session: %s", ssid);

         if (ssid != NULL) {
-                session = g_hash_table_lookup (seat->priv->sessions, ssid);
+                const char *id = ssid;
+
+                /* The public API takes an object path; internal callers
+                 * use the short session ID stored in this hash table. */
+                if (g_str_has_prefix (id, CK_DBUS_PATH "/")) {
+                        id += strlen (CK_DBUS_PATH "/");
+                }
+                session = g_hash_table_lookup (seat->priv->sessions, id);
         }

         error = ck_seat_activate_session (seat, session, context);
