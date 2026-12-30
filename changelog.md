* RDAccess 3.0 no longer works with RDAccess 1.x on the other end of the connection. It still works with RDAccess 2.0 and later. This is in line with [NVDA's removal of pickle](https://github.com/nvaccess/nvda/issues/19744).
* From now on, each major version of RDAccess also works with the previous major version on the other end of the connection. For example, RDAccess 4 will work with RDAccess 3, but not with RDAccess 2.
* The minimum compatible NVDA version is now 2026.3. Removed support for earlier versions.
* Braille gestures that address several cells, such as two routing keys pressed together, now reach the server in full.
* Updated RD Pipe dependency to version 2.0.1.
