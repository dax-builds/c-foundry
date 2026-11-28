#ifndef CFORM_LIST_H
#define CFORM_LIST_H

#include <stddef.h>

/** @file list.h
 *  @brief C/FORM capstone API contract — implement independently.
 *
 *  The representation of List is private to src/list.c.
 *  The caller owns the List object returned by list_create and must
 *  call list_destroy when finished. All functions require the contracts
 *  documented below to be finalized by the student.
 */

typedef struct List List;

typedef enum {
	LIST_OK = 0,
	LIST_ERR_ARGUMENT,
	LIST_ERR_MEMORY,
	LIST_ERR_NOT_FOUND,
	LIST_ERR_UNIMPLEMENTED
} ListStatus;

/** @brief Create an empty list.
 *  @return New list owned by caller, or NULL if allocation fails.
 */
List *list_create(void);

/** @brief Destroy a list and all its internally allocated nodes.
 *  @param list Owned list handle; decide and document NULL behavior.
 */
void list_destroy(List *list);

/** @brief Append a value to the list.
 *  @param list Valid mutable list.
 *  @param value Integer to append.
 *  @return LIST_OK on success, an explicit error otherwise.
 */
ListStatus list_push_back(List *list, int value);

/** @brief Remove the first occurrence of a value.
 *  @param list Valid mutable list.
 *  @param value Value to remove.
 *  @return LIST_OK on success; LIST_ERR_NOT_FOUND if absent.
 */
ListStatus list_remove_first(List *list, int value);

/** @brief Search the list for the first matching value.
 *  @param list Valid list.
 *  @param value Value to find.
 *  @param index_out Non-NULL output pointer, set on success.
 *  @return LIST_OK or an explicit error.
 */
ListStatus list_find(const List *list, int value, size_t *index_out);

/** @brief Read the list length.
 *  @param list Valid list.
 *  @return Current element count. Define the behavior for NULL.
 */
size_t list_length(const List *list);

#endif
