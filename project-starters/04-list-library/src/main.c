#include <stdio.h>
#include "list.h"

int main(void)
{
    List *list = list_create();
    if (list == NULL) {
        fputs("List creation not implemented or failed.\n", stderr);
        return 1;
    }

    /* TODO: menu-driven test client using only public API. */
    list_destroy(list);
    return 0;
}
