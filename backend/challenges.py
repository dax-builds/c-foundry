"""Self-contained weekly graded C challenges. Assertions are stored in backend only."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Mission:
    week: int
    name: str
    prompt: str
    header: str
    scaffold: str
    cases: tuple[str, ...]
    level: str = 'Core'
    mode: str = 'function'


def mission(week, name, prompt, header, scaffold, cases, level='Core', mode='function'):
    return Mission(week, name, prompt, header.strip()+'\n', '\n'.join(line.replace('    ', '\t', 1) if line.startswith('    ')
                              else line for line in scaffold.strip().splitlines()) + '\n', tuple(cases), level, mode)


MISSIONS = [
    mission(1, 'Your first C program', 'Write a complete C program using main(void) that prints exactly two lines: Hello, C! and I am learning programming. Include a final newline after each line.',
            '/* Standalone main program: no challenge.h required. */', '''#include <stdio.h>

int main(void)
{
    /* Print two lines, then return success. */
    return 0;
}''', ['Hello, C!\nI am learning programming.\n'], mode='program'),
    mission(2, 'Variables and arithmetic', 'Implement sum_two(a, b) and return the sum. Trace the values on paper before coding.',
            'int sum_two(int a, int b);', '''#include "challenge.h"

int sum_two(int a, int b)
{
    /* Implement this function. */
    return 0;
}''', ['CHECK(sum_two(2, 3) == 5);','CHECK(sum_two(-8, 3) == -5);','CHECK(sum_two(0, 0) == 0);','CHECK(sum_two(110, -110) == 0);',
             'for (int a = -127; a <= 127; a += 7) { '
             'for (int b = -101; b <= 101; b += 11) { '
             'if (sum_two(a, b) != a + b) { CHECK(0); goto grid_done; } '
             '} } CHECK(1); grid_done: ;']),
    mission(3, 'Absolute difference', 'Return the nonnegative absolute difference between a and b. Inputs are within -10000 to 10000.',
            'int absolute_difference(int a, int b);', '''#include "challenge.h"

int absolute_difference(int a, int b)
{
    return 0;
}''', ['CHECK(absolute_difference(5, 2) == 3);','CHECK(absolute_difference(2, 5) == 3);','CHECK(absolute_difference(-10, 2) == 12);','CHECK(absolute_difference(7, 7) == 0);']),
    mission(4, 'Validate a score', 'Return -1 for scores outside 0..100, 0 for 0..39, and 1 for 40..100.',
            'int score_status(int score);', '''#include "challenge.h"

int score_status(int score)
{
    return 0;
}''', ['CHECK(score_status(-1) == -1);','CHECK(score_status(0) == 0);','CHECK(score_status(39) == 0);','CHECK(score_status(40) == 1);','CHECK(score_status(100) == 1);','CHECK(score_status(101) == -1);']),
    mission(5, 'Sum of even numbers', 'Return the sum of even integers between 1 and n inclusive. For n <= 0 return 0. n <= 1000.',
            'int sum_even_to(int n);', '''#include "challenge.h"

int sum_even_to(int n)
{
    return 0;
}''', ['CHECK(sum_even_to(0) == 0);','CHECK(sum_even_to(-6) == 0);','CHECK(sum_even_to(1) == 0);','CHECK(sum_even_to(2) == 2);','CHECK(sum_even_to(7) == 12);','CHECK(sum_even_to(20) == 110);']),
    mission(6, 'Euclidean GCD', 'Compute greatest common divisor of nonnegative integers. If both are zero, return 0.',
            'int greatest_common_divisor(int a, int b);', '''#include "challenge.h"

int greatest_common_divisor(int a, int b)
{
    return 0;
}''', ['CHECK(greatest_common_divisor(0, 0) == 0);','CHECK(greatest_common_divisor(10, 0) == 10);','CHECK(greatest_common_divisor(12, 18) == 6);','CHECK(greatest_common_divisor(17, 19) == 1);','CHECK(greatest_common_divisor(81, 27) == 27);']),
    mission(7, 'Array maximum', 'Return the largest element of a nonempty array. The pointer is valid and count >= 1.',
            '#include <stddef.h>\nint array_maximum(const int *values, size_t count);', '''#include "challenge.h"

int array_maximum(const int *values, size_t count)
{
    return 0;
}''', ['{ int x[] = {1}; CHECK(array_maximum(x, 1) == 1); }','{ int x[] = {-9, -2, -7}; CHECK(array_maximum(x, 3) == -2); }','{ int x[] = {5, 12, 12, 2}; CHECK(array_maximum(x, 4) == 12); }','{ int x[] = {0, 0, 0}; CHECK(array_maximum(x, 3) == 0); }']),
    mission(8, 'Length of a C string', 'Implement string_length without calling strlen. Input is a valid null-terminated string.',
            '#include <stddef.h>\nsize_t string_length(const char *text);', '''#include "challenge.h"

size_t string_length(const char *text)
{
    return 0;
}''', ['CHECK(string_length("") == 0U);','CHECK(string_length("A") == 1U);','CHECK(string_length("C programming") == 13U);','CHECK(string_length("abc def") == 7U);']),
    mission(9, 'Swap through pointers', 'Exchange the integer values pointed to by a and b. Both pointers are valid.',
            'void swap_values(int *a, int *b);', '''#include "challenge.h"

void swap_values(int *a, int *b)
{
    /* Implement a safe swap using a temporary value. */
}''', ['{ int a=1,b=7; swap_values(&a,&b); CHECK(a==7 && b==1); }','{ int a=-20,b=0; swap_values(&a,&b); CHECK(a==0 && b==-20); }','{ int a=4; swap_values(&a,&a); CHECK(a==4); }']),
    mission(10, 'Allocate a numeric sequence', 'Allocate count ints, initialize element i to (int)i, return pointer; for count 0 return NULL. Caller frees. count <= 200.',
            '#include <stddef.h>\nint *make_sequence(size_t count);', '''#include "challenge.h"
#include <stdlib.h>

int *make_sequence(size_t count)
{
    return NULL;
}''', ['CHECK(make_sequence(0) == NULL);','{ int *x=make_sequence(1); CHECK(x!=NULL && x[0]==0); free(x); }','{ int *x=make_sequence(6); CHECK(x!=NULL && x[0]==0 && x[3]==3 && x[5]==5); free(x); }']),
    mission(11, 'Structure and validation', 'Return -1 for invalid marks outside 0..100, 0 for marks below 40, and 1 otherwise.',
            'struct Student { int id; int mark; };\nint is_passing_student(struct Student student);', '''#include "challenge.h"

int is_passing_student(struct Student student)
{
    return 0;
}''', ['CHECK(is_passing_student((struct Student){1,40}) == 1);','CHECK(is_passing_student((struct Student){5,39}) == 0);','CHECK(is_passing_student((struct Student){1,-1}) == -1);','CHECK(is_passing_student((struct Student){8,101}) == -1);']),
    mission(12, 'Bit-mask operations', 'Return value with bit at index set (index 0..31); do not change other bits. Assumes 32-bit unsigned.',
            'unsigned int set_bit(unsigned int value, unsigned int index);', '''#include "challenge.h"

unsigned int set_bit(unsigned int value, unsigned int index)
{
    return 0U;
}''', ['CHECK(set_bit(0U,0U)==1U);','CHECK(set_bit(0U,3U)==8U);','CHECK(set_bit(5U,1U)==7U);','CHECK(set_bit(0U,31U)==2147483648U);']),
    mission(13, 'Clamp a value', 'Return lo if value is below lo, hi if above hi, else value. lo <= hi.',
            'int clamp_value(int value, int lo, int hi);', '''#include "challenge.h"

int clamp_value(int value, int lo, int hi)
{
    return 0;
}''', ['CHECK(clamp_value(-2,0,10)==0);','CHECK(clamp_value(12,0,10)==10);','CHECK(clamp_value(5,0,10)==5);','CHECK(clamp_value(5,5,5)==5);','CHECK(clamp_value(-10,-5,-1)==-5);']),
    mission(14, 'First unique element', 'Return first integer whose value occurs exactly once in an array; return -1 when absent. Input values are nonnegative.',
            '#include <stddef.h>\nint first_unique(const int *items, size_t count);', '''#include "challenge.h"

int first_unique(const int *items, size_t count)
{
    return -1;
}''', ['{int x[]={4,2,4,6,2};CHECK(first_unique(x,5)==6);}','{int x[]={1,1,2,2};CHECK(first_unique(x,4)==-1);}','{int x[]={9};CHECK(first_unique(x,1)==9);}','CHECK(first_unique(NULL,0)==-1);']),
    mission(15, 'Binary search', 'Search ascending sorted array. Return index of a match or -1 if absent. All numbers are distinct; count <= 1000.',
            '#include <stddef.h>\nint binary_search_index(const int *values, size_t count, int target);', '''#include "challenge.h"

int binary_search_index(const int *values, size_t count, int target)
{
    return -1;
}''', ['CHECK(binary_search_index(NULL,0,7)==-1);','{int x[]={2,5,9,16,20};CHECK(binary_search_index(x,5,2)==0);}','{int x[]={2,5,9,16,20};CHECK(binary_search_index(x,5,20)==4);}','{int x[]={2,5,9,16,20};CHECK(binary_search_index(x,5,6)==-1);}','{int x[]={2,5,9,16,20};CHECK(binary_search_index(x,5,9)==2); }']),
    mission(16, 'Allocate a linked-list node', 'Allocate a new head node with given value and next pointing to old_head. Return NULL if allocation fails.',
            'struct Node { int value; struct Node *next; };\nstruct Node *prepend_node(struct Node *old_head, int value);', '''#include "challenge.h"
#include <stdlib.h>

struct Node *prepend_node(struct Node *old_head, int value)
{
    return NULL;
}''', ['{struct Node *x=prepend_node(NULL,5);CHECK(x!=NULL && x->value==5 && x->next==NULL);free(x);}','{struct Node old={7,NULL};struct Node *x=prepend_node(&old,-3);CHECK(x!=NULL && x->value==-3 && x->next==&old);free(x); }']),
    mission(17, 'Count linked-list nodes', 'Walk the next pointers and return number of nodes; accept NULL as empty list.',
            '#include <stddef.h>\nstruct Node { int value; struct Node *next; };\nsize_t linked_length(const struct Node *head);', '''#include "challenge.h"

size_t linked_length(const struct Node *head)
{
    return 0;
}''', ['CHECK(linked_length(NULL)==0U);','{struct Node a={1,NULL};CHECK(linked_length(&a)==1U);}','{struct Node c={3,NULL};struct Node b={2,&c};struct Node a={1,&b};CHECK(linked_length(&a)==3U); }']),
    mission(18, 'Search a binary tree', 'Return 1 if binary search tree contains target, otherwise 0. Empty tree returns 0.',
            'struct TreeNode { int value; struct TreeNode *left; struct TreeNode *right; };\nint tree_contains(const struct TreeNode *root, int target);', '''#include "challenge.h"

int tree_contains(const struct TreeNode *root, int target)
{
    return 0;
}''', ['CHECK(tree_contains(NULL,7)==0);','{struct TreeNode a={10,NULL,NULL};CHECK(tree_contains(&a,10)==1);CHECK(tree_contains(&a,2)==0);}','{struct TreeNode a={2,NULL,NULL};struct TreeNode c={12,NULL,NULL};struct TreeNode b={8,&a,&c};CHECK(tree_contains(&b,12)==1);CHECK(tree_contains(&b,2)==1);CHECK(tree_contains(&b,11)==0); }']),
    mission(19, 'List initialization', 'Initialize List with head=NULL and count=0, and report count. Do not use global variables.',
            '#include <stddef.h>\nstruct Node { int value; struct Node *next; };\nstruct List { struct Node *head; size_t count; };\nvoid list_initialize(struct List *list);\nsize_t list_count(const struct List *list);', '''#include "challenge.h"

void list_initialize(struct List *list)
{
}

size_t list_count(const struct List *list)
{
    return 0;
}''', ['{struct List x;list_initialize(&x);CHECK(x.head==NULL && x.count==0U);CHECK(list_count(&x)==0U);}','{struct Node n={3,NULL};struct List x={&n,1};CHECK(list_count(&x)==1U); }']),
    mission(20, 'List push_front', 'Insert at head, increment count, return 0 on success or -1 on allocation failure. Caller frees nodes.',
            '#include <stddef.h>\nstruct Node { int value; struct Node *next; };\nstruct List { struct Node *head; size_t count; };\nint list_push_front(struct List *list, int value);', '''#include "challenge.h"
#include <stdlib.h>

int list_push_front(struct List *list, int value)
{
    return -1;
}''', ['{struct List l={NULL,0};CHECK(list_push_front(&l,4)==0);CHECK(l.count==1 && l.head!=NULL && l.head->value==4 && l.head->next==NULL);free(l.head);}','{struct List l={NULL,0};CHECK(list_push_front(&l,4)==0);CHECK(list_push_front(&l,7)==0);CHECK(l.count==2 && l.head->value==7 && l.head->next->value==4);free(l.head->next);free(l.head); }']),
    mission(21, 'Parse unsigned decimal', 'Parse a nonempty decimal string into unsigned int. Reject invalid characters and overflow with -1. Return 0 on success; set *output only on success.',
            'int parse_unsigned(const char *text, unsigned int *output);', '''#include "challenge.h"
#include <limits.h>

int parse_unsigned(const char *text, unsigned int *output)
{
    return -1;
}''', ['{unsigned int v=123;CHECK(parse_unsigned("0",&v)==0 && v==0U);}','{unsigned int v=123;CHECK(parse_unsigned("4294967295",&v)==0 && v==4294967295U);}','{unsigned int v=17;CHECK(parse_unsigned("12x",&v)==-1 && v==17U);}','{unsigned int v=17;CHECK(parse_unsigned("",&v)==-1 && v==17U);}','{unsigned int v=17;CHECK(parse_unsigned("4294967296",&v)==-1 && v==17U); }']),
    mission(22, 'Reverse a linked list', 'Reverse next links in place; do not allocate nodes. *head may be NULL.',
            'struct Node { int value; struct Node *next; };\nvoid reverse_list(struct Node **head);', '''#include "challenge.h"

void reverse_list(struct Node **head)
{
}''', ['{struct Node *h=NULL;reverse_list(&h);CHECK(h==NULL);}','{struct Node a={1,NULL};struct Node *h=&a;reverse_list(&h);CHECK(h==&a && h->next==NULL);}','{struct Node c={3,NULL};struct Node b={2,&c};struct Node a={1,&b};struct Node *h=&a;reverse_list(&h);CHECK(h==&c && c.next==&b && b.next==&a && a.next==NULL); }']),
    mission(23, 'Count set bits', 'Return the number of one bits in an unsigned int without compiler builtins.',
            'unsigned int population_count(unsigned int value);', '''#include "challenge.h"

unsigned int population_count(unsigned int value)
{
    return 0U;
}''', ['CHECK(population_count(0U)==0U);','CHECK(population_count(1U)==1U);','CHECK(population_count(15U)==4U);','CHECK(population_count(0x80000000U)==1U);','CHECK(population_count(0xffffffffU)==32U);']),
    mission(24, 'Validate list invariants', 'Return 1 if list has no cycle and its stored count equals reachable nodes; otherwise return 0. For empty list count must be 0.',
            '#include <stddef.h>\nstruct Node { int value; struct Node *next; };\nstruct List { struct Node *head; size_t count; };\nint list_is_valid(const struct List *list);', '''#include "challenge.h"

int list_is_valid(const struct List *list)
{
    return 0;
}''', ['{struct List l={NULL,0};CHECK(list_is_valid(&l)==1);}','{struct List l={NULL,2};CHECK(list_is_valid(&l)==0);}','{struct Node a={1,NULL};struct List l={&a,1};CHECK(list_is_valid(&l)==1);}','{struct Node b={2,NULL};struct Node a={1,&b};struct List l={&a,2};CHECK(list_is_valid(&l)==1);l.count=1;CHECK(list_is_valid(&l)==0);}','{struct Node a={1,NULL};a.next=&a;struct List l={&a,1};CHECK(list_is_valid(&l)==0); }']),
]

assert len(MISSIONS) == 24


def harness(m, marker):
    test_body = '\n'.join('    ' + case for case in m.cases)
    return ('#include <stddef.h>\n#include <stdlib.h>\n#include <stdio.h>\n'
            '#include "challenge.h"\n'
            'static int checks = 0;\nstatic int fails = 0;\n'
            '#define CHECK(x) do { ++checks; if (!(x)) { ++fails; '
            'fprintf(stderr, "FAIL case %d, line %d\\n", checks, __LINE__); } '
            '} while (0)\n'
            'int main(void)\n{\n' + test_body + '\n'
            f'    printf("{marker} %d/%d\\n", checks - fails, checks);\n'
            '    return fails ? 1 : 0;\n}\n')
