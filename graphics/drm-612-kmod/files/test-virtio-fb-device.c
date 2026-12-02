/* SPDX-License-Identifier: BSD-2-Clause
 * Explicit disposable-VM control for the VirtIO framebuffer object extent.
 * Creates framebuffers only; never modesets or changes the active scanout.
 */
#include <sys/types.h>
#include <sys/ioctl.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <drm.h>
#include <drm_mode.h>
#include <drm_fourcc.h>

static unsigned int failures;

static void
check(int ok, const char *what)
{
	if (!ok) {
		perror(what);
		exit(2);
	}
}

static void
refuse(int fd, struct drm_mode_fb_cmd2 fb, const char *what)
{
	int rc, saved;
	uint32_t id;

	errno = 0;
	rc = ioctl(fd, DRM_IOCTL_MODE_ADDFB2, &fb);
	saved = errno;
	if (rc == 0) {
		id = fb.fb_id;
		check(ioctl(fd, DRM_IOCTL_MODE_RMFB, &id) == 0,
		    "remove unexpectedly accepted framebuffer");
		fprintf(stderr, "FAIL accepted %s\n", what);
		failures++;
	} else if (saved != EINVAL) {
		fprintf(stderr, "FAIL %s returned errno=%d, expected EINVAL\n",
		    what, saved);
		failures++;
	} else {
		printf("PASS refused %s with EINVAL\n", what);
	}
}

int
main(int argc, char **argv)
{
	int fd;
	char name[64] = {0};
	struct drm_version ver = { .name_len = sizeof(name) - 1, .name = name };
	struct drm_mode_create_dumb bo = { .width = 64, .height = 64, .bpp = 32 };
	struct drm_mode_destroy_dumb destroy;
	struct drm_mode_fb_cmd2 fb = { .width = 64, .height = 64,
	    .pixel_format = DRM_FORMAT_XRGB8888 };
	struct drm_mode_fb_cmd2 bad;
	uint32_t id;

	if (argc != 3 || strcmp(argv[2], "--disposable-virtio-test") != 0) {
		fprintf(stderr, "usage: %s /dev/dri/cardN --disposable-virtio-test\n",
		    argv[0]);
		return (2);
	}
	setvbuf(stdout, NULL, _IONBF, 0);
	fd = open(argv[1], O_RDWR);
	check(fd >= 0, "open DRM node");
	check(ioctl(fd, DRM_IOCTL_VERSION, &ver) == 0, "DRM version");
	if (strcmp(name, "virtio_gpu") != 0) {
		fprintf(stderr, "refusing driver %s; expected virtio_gpu\n", name);
		close(fd);
		return (2);
	}
	check(ioctl(fd, DRM_IOCTL_MODE_CREATE_DUMB, &bo) == 0, "create dumb buffer");
	destroy.handle = bo.handle;
	if (bo.pitch != 256 || bo.size != 16384) {
		fprintf(stderr, "unexpected geometry: pitch=%u size=%llu\n",
		    bo.pitch, (unsigned long long)bo.size);
		check(ioctl(fd, DRM_IOCTL_MODE_DESTROY_DUMB, &destroy) == 0,
		    "destroy unexpected buffer");
		close(fd);
		return (2);
	}
	printf("driver=%s handle=%u pitch=%u size=%llu\n", name, bo.handle,
	    bo.pitch, (unsigned long long)bo.size);
	fb.handles[0] = bo.handle;
	fb.pitches[0] = bo.pitch;
	check(ioctl(fd, DRM_IOCTL_MODE_ADDFB2, &fb) == 0, "exact-fit framebuffer");
	id = fb.fb_id;
	check(ioctl(fd, DRM_IOCTL_MODE_RMFB, &id) == 0, "remove exact-fit framebuffer");
	puts("PASS accepted exact-fit framebuffer");
	bad = fb; bad.fb_id = 0; bad.height = 65;
	refuse(fd, bad, "one extra visible row");
	bad = fb; bad.fb_id = 0; bad.offsets[0] = 4;
	refuse(fd, bad, "four-byte offset overrun");
	bad = fb; bad.fb_id = 0; bad.pitches[0] = 512;
	refuse(fd, bad, "doubled row stride overrun");
	bad = fb; bad.fb_id = 0; bad.offsets[0] = 16384;
	refuse(fd, bad, "object-sized offset overrun");
	fb.fb_id = 0;
	check(ioctl(fd, DRM_IOCTL_MODE_ADDFB2, &fb) == 0,
	    "exact-fit framebuffer after refusals");
	id = fb.fb_id;
	check(ioctl(fd, DRM_IOCTL_MODE_RMFB, &id) == 0, "remove final framebuffer");
	puts("PASS accepted exact-fit framebuffer after refusals");
	check(ioctl(fd, DRM_IOCTL_MODE_DESTROY_DUMB, &destroy) == 0, "destroy buffer");
	check(close(fd) == 0, "close DRM node");
	printf("VirtIO device extent: 2 positive / 4 refusal cases, failures=%u\n",
	    failures);
	return (failures ? 1 : 0);
}
