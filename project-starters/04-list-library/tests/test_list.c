#include <assert.h>
#include <stdio.h>
#include "list.h"

int main(void)
{
    List *list = list_create();
    assert(list != NULL && "Implement list_create before this test can pass");
    assert(list_length(list) == 0);
    /* TODO: tests for insert/remove/find/NULL/failure/cleanup. */
    list_destroy(list);
    puts("List starter tests passed.");
    return 0;
}
