CC ?= cc
CFLAGS ?= -O2 -std=c99 -Wall -Wextra -Werror
LDFLAGS ?=
OUT ?= e25-contract
.PHONY: all check clean
all: $(OUT)
$(OUT): e25.c
	$(CC) $(CFLAGS) $< $(LDFLAGS) -o $@
check: all
	./$(OUT) --selftest
clean:
	rm -f $(OUT)
