# Capstone: repair-ticket queue

A volunteer repair desk needs a small local tool to track numbered tickets.
Ticket numbers may repeat when an item needs another visit. Build a reusable
linked-list library for the queue and link the demo against it.

- Store entries privately in the library. The demo should work through
  `include/list.h` and its documented error codes.
- Try this scenario by hand. Start an empty queue. Add 17, 29, and 17.
  Search for 17, remove its first occurrence, then verify that the other 17
  remains. Empty the queue and try a lookup again.
- Write another scenario that opens two queues and changes only one. Check
  that creating and destroying a queue leaves no owned allocations behind.
- Add a README example for a new caller. Explain handle ownership, duplicate
  values, and what callers can expect after an error. Doxygen is optional.

Run `make` to build `liblist.a` and the demo, `make test` for the starter
tests, and `make run` to use the demo. The starter tests fail until you
implement the library. Extend them with your two queue scenarios.

The app supplies 15 targeted library assertions. Test the menu and review
the documentation yourself.
