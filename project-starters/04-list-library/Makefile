CC ?= gcc
AR ?= ar
CFLAGS ?= -std=c17 -Wall -Wextra -Wpedantic -g
CPPFLAGS ?= -Iinclude

.PHONY: all clean test run docs
all: liblist.a demo

src/list.o: src/list.c include/list.h
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

liblist.a: src/list.o
	$(AR) rcs $@ $^

demo: src/main.c liblist.a include/list.h
	$(CC) $(CPPFLAGS) $(CFLAGS) src/main.c liblist.a -o $@

tests/test_list: tests/test_list.c liblist.a include/list.h
	$(CC) $(CPPFLAGS) $(CFLAGS) tests/test_list.c liblist.a -o $@

test: tests/test_list
	./tests/test_list

run: demo
	./demo

docs:
	doxygen Doxyfile

clean:
	rm -f src/*.o liblist.a demo tests/test_list
	rm -rf docs/html docs/latex
