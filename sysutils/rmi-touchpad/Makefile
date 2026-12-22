PORTNAME=	rmi-touchpad
DISTVERSION=	1.0.0
CATEGORIES=	sysutils
MASTER_SITES=	GH

MAINTAINER=	grigio@users.noreply.github.com
COMMENT=	Userspace RMI4 touchpad daemon for Synaptics I2C HID touchpads
WWW=		https://github.com/grigio/rmi-touchpad

LICENSE=	BSD2CLAUSE
LICENSE_FILE=	${WRKSRC}/LICENSE

USE_GITHUB=	yes
GH_ACCOUNT=	grigio
GH_PROJECT=	rmi-touchpad
GH_TAGNAME=	v1.0.0

SUB_FILES=	pkg-message
USE_RC_SUBR=	rmi_touchpad

PLIST_FILES=	sbin/rmi-touchpad

.include <bsd.port.mk>
