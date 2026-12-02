Use a signal beyond the native kernel range for invalid-signal assertions.
FreeBSD SIGRTMAX is126 while kernel signals127 and128 are valid.
Keep all original return-value and errno assertions for an actually invalid
signal, and retain the original candidate on other systems.

--- compiler-rt/test/sanitizer_common/TestCases/Posix/signal.cpp.orig
+++ compiler-rt/test/sanitizer_common/TestCases/Posix/signal.cpp
@@ -9,0 +10,7 @@
+
+// FreeBSD reserves valid signal numbers above its public realtime range.
+#if defined(__FreeBSD__)
+# define INVALID_SIGNAL_NUMBER (_SIG_MAXSIG + 1)
+#elif defined(SIGRTMAX)
+# define INVALID_SIGNAL_NUMBER (SIGRTMAX + 1)
+#endif
@@ -70 +77 @@
-        SIGRTMAX + 1,
+        INVALID_SIGNAL_NUMBER,
@@ -104 +111 @@
-        SIGRTMAX + 1,
+        INVALID_SIGNAL_NUMBER,
@@ -128 +135 @@
-        SIGRTMAX + 1,
+        INVALID_SIGNAL_NUMBER,
@@ -164 +171 @@
-        SIGRTMAX + 1,
+        INVALID_SIGNAL_NUMBER,
@@ -196 +203 @@
-        SIGRTMAX + 1,
+        INVALID_SIGNAL_NUMBER,
@@ -236 +243 @@
-        SIGRTMAX + 1,
+        INVALID_SIGNAL_NUMBER,
@@ -266 +273 @@
-        SIGRTMAX + 1,
+        INVALID_SIGNAL_NUMBER,
