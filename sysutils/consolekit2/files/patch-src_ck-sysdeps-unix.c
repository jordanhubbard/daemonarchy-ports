--- src/ck-sysdeps-unix.c.orig	2026-04-17 08:41:44 UTC
+++ src/ck-sysdeps-unix.c
@@ -239,6 +239,15 @@
         kb_ok = 1;
 #endif

+#if defined(__FreeBSD__) || defined(__FreeBSD_kernel__)
+        /* A serial-primary /dev/console can pass CONS_GETVERS without
+         * supporting the VT ioctls used by the monitor. */
+        if (kb_ok) {
+                int active = 0;
+                kb_ok = ioctl (fd, VT_GETACTIVE, &active) == 0 && active > 0;
+        }
+#endif
+
 #if defined(__FreeBSD__) || defined(__FreeBSD_kernel__) || defined (__DragonFly__)
         return ((isatty (fd) || g_strcmp0 (fnam, "/dev/consolectl") == 0) && kb_ok);
 #else
@@ -354,11 +363,21 @@
                 goto done;
         }

+#if defined(__FreeBSD__) || defined(__FreeBSD_kernel__)
+        /* Preserve a working /dev/console when available. The video VT is
+         * the fallback when the primary console is serial. */
+        fd = ck_open_a_console ("/dev/ttyv0");
+        if (fd >= 0) {
+                goto done;
+        }
+#endif
+
         for (fd = 0; fd < 3; fd++) {
                 if (ck_fd_is_a_console (fd, "")) {
                         goto done;
                 }
         }
+        fd = -1;
  done:
         return fd;
 }
@@ -390,15 +390,15 @@ static gchar *
 
 /* Call g_free on string when done using it. [transfer: full] */
 static gchar *
-get_rundir (guint uid)
+get_rundir (struct passwd *pwent)
 {
         const gchar *base;
 
         TRACE ();
 
-        base = RUNDIR "/user";
+        base = RUNDIR "/xdg";
 
-        return g_strdup_printf ("%s/%d", base, uid);
+        return g_strdup_printf ("%s/%s", base, pwent->pw_name);
 }
 
 static gboolean
@@ -408,7 +408,7 @@ create_rundir_base (guint uid)
 
         TRACE ();
 
-        base = RUNDIR "/user";
+        base = RUNDIR "/xdg";
 
         /* Create the base directory that we will own. */
         if (g_mkdir_with_parents (base, S_IRWXU | S_IRGRP | S_IXGRP | S_IROTH | S_IXOTH) != 0) {
@@ -477,7 +477,7 @@ ck_generate_runtime_dir_for_user (guint uid)
                 return NULL;
         }
 
-        dest = get_rundir (uid);
+        dest = get_rundir (pwent);
 
         /* Ensure any files from the last session are removed */
         if (g_file_test (dest, G_FILE_TEST_EXISTS) == TRUE) {
@@ -512,10 +512,19 @@ ck_remove_runtime_dir_for_user (guint uid)
 ck_remove_runtime_dir_for_user (guint uid)
 {
         gchar        *dest;
+        struct passwd *pwent;
 
         TRACE ();
 
-        dest = get_rundir (uid);
+        errno = 0;
+        pwent = getpwuid (uid);
+        if (pwent == NULL) {
+                g_warning ("Unable to lookup UID: %s", g_strerror (errno));
+                errno = 0;
+                return FALSE;
+        }
+
+        dest = get_rundir (pwent);
 
         /* attempt to remove the tmpfs */
         ck_remove_tmpfs (uid, dest);
