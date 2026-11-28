#include "list.h"

#include <stdlib.h>

struct node {
	int value;
	struct node *next;
};

struct List {
	struct node *head;
	size_t count;
};

List *list_create(void)
{
	return calloc(1, sizeof(List));
}

void list_destroy(List *list)
{
	if (list) {
		while (list->head) {
			struct node *node = list->head;

			list->head = node->next;
			free(node);
		}
		free(list);
	}
}

ListStatus list_push_back(List *list, int value)
{
	struct node **link;
	struct node *node;

	if (!list)
		return LIST_ERR_ARGUMENT;
	node = malloc(sizeof(*node));
	if (!node)
		return LIST_ERR_MEMORY;
	node->value = value;
	node->next = NULL;
	for (link = &list->head; *link; link = &(*link)->next)
		;
	*link = node;
	list->count++;
	return LIST_OK;
}

ListStatus list_remove_first(List *list, int value)
{
	struct node **link;
	struct node *node;

	if (!list)
		return LIST_ERR_ARGUMENT;
	for (link = &list->head; *link; link = &(*link)->next) {
		if ((*link)->value == value) {
			node = *link;
			*link = node->next;
			free(node);
			list->count--;
			return LIST_OK;
		}
	}
	return LIST_ERR_NOT_FOUND;
}

ListStatus list_find(const List *list, int value, size_t *index_out)
{
	const struct node *node;
	size_t i = 0;

	if (!list || !index_out)
		return LIST_ERR_ARGUMENT;
	for (node = list->head; node; node = node->next) {
		if (node->value == value) {
			*index_out = i;
			return LIST_OK;
		}
		i++;
	}
	return LIST_ERR_NOT_FOUND;
}

size_t list_length(const List *list)
{
	return list ? list->count : 0;
}
