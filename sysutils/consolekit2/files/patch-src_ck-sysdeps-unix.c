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
@@ -529,14 +557,51 @@
         return TRUE;
 }

+#if defined(__FreeBSD__) || defined(__FreeBSD_kernel__)
+static int
+ck_get_private_console_fd (void)
+{
+        int fd;
+        int saved_errno;
+
+        fd = ck_get_a_console_fd ();
+        if (fd < 0) {
+                return -1;
+        }
+        /* Standard descriptors returned as a last resort are borrowed. */
+        if (fd < 3) {
+                return fcntl (fd, F_DUPFD_CLOEXEC, 3);
+        }
+        if (fcntl (fd, F_SETFD, FD_CLOEXEC) == -1) {
+                saved_errno = errno;
+                close (fd);
+                errno = saved_errno;
+                return -1;
+        }
+        return fd;
+}
+#endif
+
 gboolean
 ck_wait_for_active_console_num (int   console_fd,
                                 guint num)
 {
         gboolean ret;
         int      res;
+#ifdef VT_WAITACTIVE
+        int      saved_errno;
+#endif

         g_assert (console_fd != -1);
+
+#if defined(__FreeBSD__) || defined(__FreeBSD_kernel__)
+        /* Each waiter owns its descriptor. Reopening the shared monitor fd
+         * would race other threads still blocked in VT_WAITACTIVE. */
+        console_fd = ck_get_private_console_fd ();
+        if (console_fd == -1) {
+                return FALSE;
+        }
+#endif

  again:
         ret = FALSE;
@@ -545,7 +610,9 @@
 #ifdef VT_WAITACTIVE
         g_debug ("VT_WAITACTIVE for vt %d", num);
         res = ioctl (console_fd, VT_WAITACTIVE, num);
+        saved_errno = errno;
         g_debug ("VT_WAITACTIVE for vt %d returned %d", num, res);
+        errno = saved_errno;
 #else
         res = ERROR;
         errno = ENOTSUP;
@@ -561,6 +628,19 @@
                                   num,
                                   errmsg);
                        goto again;
+#if defined(__FreeBSD__) || defined(__FreeBSD_kernel__)
+                } else if (errno == EIO || errno == ENXIO || errno == EBADF) {
+                        /* getty/login can revoke ttyv0 while we are waiting.
+                         * Open a newly validated VT fd; never spin on the
+                         * revoked descriptor or close another waiter's fd. */
+                        close (console_fd);
+                        g_usleep (100000);
+                        console_fd = ck_get_private_console_fd ();
+                        if (console_fd != -1) {
+                                goto again;
+                        }
+                        goto out;
+#endif
                 } else if (errno == ENOTSUP) {
                         g_debug ("Console activation not supported on this system");
                 } else {
@@ -574,6 +654,11 @@
         ret = TRUE;

  out:
+#if defined(__FreeBSD__) || defined(__FreeBSD_kernel__)
+        if (console_fd != -1) {
+                close (console_fd);
+        }
+#endif
         return ret;
 }

@@ -585,6 +670,14 @@
         int      res;

         g_assert (console_fd != -1);
+
+#if defined(__FreeBSD__) || defined(__FreeBSD_kernel__)
+        /* The monitor's original fd may have been revoked since startup. */
+        console_fd = ck_get_private_console_fd ();
+        if (console_fd == -1) {
+                return FALSE;
+        }
+#endif

         ret = FALSE;

@@ -606,5 +699,8 @@
                 }
         }

+#if defined(__FreeBSD__) || defined(__FreeBSD_kernel__)
+        close (console_fd);
+#endif
         return ret;
 }
