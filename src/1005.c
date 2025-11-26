// test_05_complex_exp.c
int main() {
    int a = 10;
    int b = 2;
    int c = -5;

    // 逻辑：(10 - 2) * (-5) + 2 = 8 * -5 + 2 = -40 + 2 = -38
    int res = (a - b) * c + b;

    // 测试连续的一元运算符 (虽然文法允许，看编译器是否支持)
    // - -5 = 5
    int d = -c;

    printf("res is %d, d is %d", res, d);
    return 0;
}