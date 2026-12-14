# RDAccess: Remote Desktop Accessibility for NVDA
# Copyright 2026 Leonard de Ruijter <alderuijter@gmail.com>
# License: GNU General Public License version 2.0 or later

"""Access to NVDA symbols that moved, or that differ across the supported NVDA versions.

The braille symbols live in the ``braille.display``, ``braille.constants``, ``braille.extensions`` and
``braille.input`` packages.

On NVDA 2027.1 and later the ``GENERIC_READ``, ``GENERIC_WRITE`` and ``DUPLICATE_SAME_ACCESS``
constants live in the ``winBindings.kernel32.GENERIC`` and ``winBindings.kernel32.DUPLICATE``
enums. On earlier versions they are still module attributes of ``winKernel``.

Symbols that do not already name braille are re-exported with a ``braille``/``BRAILLE`` prefix so
they read unambiguously through the ``nvdaCompat`` namespace.
"""

from __future__ import annotations

import buildVersion
from braille.constants import AUTOMATIC_PORT as BRAILLE_AUTOMATIC_PORT
from braille.display.driver import BrailleDisplayDriver
from braille.display.gesture import BrailleDisplayGesture
from braille.extensions import (
	decide_enabled as braille_decide_enabled,
	displayChanged as braille_displayChanged,
)
from braille.input.gesture import BrailleInputGesture

_NVDA_VERSION = (buildVersion.version_year, buildVersion.version_major)
_NVDA_2027_1_OR_LATER = _NVDA_VERSION >= (2027, 1)

if _NVDA_2027_1_OR_LATER:
	from winBindings.kernel32 import DUPLICATE, GENERIC

	DUPLICATE_SAME_ACCESS = DUPLICATE.SAME_ACCESS
	GENERIC_READ = GENERIC.READ
	GENERIC_WRITE = GENERIC.WRITE
else:
	from winKernel import DUPLICATE_SAME_ACCESS, GENERIC_READ, GENERIC_WRITE

__all__ = (
	"BRAILLE_AUTOMATIC_PORT",
	"BrailleDisplayDriver",
	"BrailleDisplayGesture",
	"BrailleInputGesture",
	"braille_decide_enabled",
	"braille_displayChanged",
	"DUPLICATE_SAME_ACCESS",
	"GENERIC_READ",
	"GENERIC_WRITE",
)
