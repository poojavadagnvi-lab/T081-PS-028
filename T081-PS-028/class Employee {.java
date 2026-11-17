```java
class Employee
{
    int id;
    String name;
    double salary;

    void display()
    {
        System.out.println("Employee Details");
        System.out.println("--------------------");
        System.out.println("Employee ID: " + id);
        System.out.println("Employee Name: " + name);
        System.out.println("Employee Salary: " + salary);
    }

    public static void main(String args[])
    {
        Employee e1 = new Employee();

        e1.id = 101;
        e1.name = "Pavithra";
        e1.salary = 25000;

        e1.display();
    