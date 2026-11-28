#include "list.h"

/* This is a compileable scaffold, NOT a working list implementation.
 * Implement your private node representation and all operations yourself.
 * Keep node details out of the public header. */
struct List {
	size_t count; /* TODO: add privately owned node pointer(s) */
};

List *list_create(void)
{
	/* TODO: allocate List, initialize invariants, handle failure. */
	return NULL;
}

void list_destroy(List *list)
{
	/* TODO: release nodes, then release the List handle. */
	(void)list;
}

ListStatus list_push_back(List *list, int value)
{
	(void)list;
	(void)value;
	return LIST_ERR_UNIMPLEMENTED;
}

ListStatus list_remove_first(List *list, int value)
{
	(void)list;
	(void)value;
	return LIST_ERR_UNIMPLEMENTED;
}

ListStatus list_find(const List *list, int value, size_t *index_out)
{
	(void)list;
	(void)value;
	(void)index_out;
	return LIST_ERR_UNIMPLEMENTED;
}

size_t list_length(const List *list)
{
	(void)list;
	return 0;
}
