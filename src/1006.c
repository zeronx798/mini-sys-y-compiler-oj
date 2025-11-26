// test_06_global.c
int global_a = 100;
int global_b = 200;

int main() {
    int global_a = 5; // 局部变量覆盖全局变量

    // 应该是 5 + 200 = 205
    int res = global_a + global_b;
    printf("res = %d", res);

    return 0;
}