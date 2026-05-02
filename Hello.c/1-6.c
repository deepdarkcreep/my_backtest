#include <stdio.h>
/* verify the value of the expression: getchar() != EOF*/
int main()
{
    int c;
    while (c= getchar() != EOF)
        printf("%d\n", c);
    printf("%d - at EOF\n", c);
}
