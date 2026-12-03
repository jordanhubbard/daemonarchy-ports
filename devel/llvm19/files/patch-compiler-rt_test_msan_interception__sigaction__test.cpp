Preserve the FreeBSD strong-wrapper ABI and classify the weak-wrapper test.
The original native duplicate-symbol failure and loader control are retained.

--- compiler-rt/test/msan/interception_sigaction_test.cpp.orig
+++ compiler-rt/test/msan/interception_sigaction_test.cpp
@@ -1,0 +2,4 @@
+// FreeBSD uses strong sanitizer wrappers because its loader gives strong
+// DSO definitions priority over weak executable definitions in PIC calls.
+// This test requires weak public sigaction interposition.
+// UNSUPPORTED: freebsd
