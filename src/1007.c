// test_07_scope.c
int main() {
    int x = 1;
    int y = 2;

    printf("Outer: x=%d, y=%d\n", x, y);

    {
        // 这是一个新的 block
        int x = 10; // 这里的 x 是新的，覆盖外部的 x
        // y 依然是外部的 2
        int z = x + y; // 10 + 2 = 12
        printf("Inner: x=%d, z=%d\n", x, z);
    }

    // 回到外部，x 应该恢复为 1
    printf("Back: x=%d", x);
    return 0;
}