// test_04_input_mul.c
int main() {
    int x;
    int y;
    x = getint(); // 假设输入 10
    y = getint(); // 假设输入 3

    int prod = x * y;
    int div = x / y;
    int mod = x % y;

    // 10 * 3 = 30, 10 / 3 = 3, 10 % 3 = 1
    printf("%d * %d = %d", x, y, prod);
    printf("\n"); // 测试单独的换行
    printf("Div: %d, Mod: %d", div, mod);
    return 0;
}